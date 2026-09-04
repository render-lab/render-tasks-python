"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.bounded import assert_json_limit
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    required,
)

from . import types as t


def nonempty(value: str, message: str) -> None:
    if not value.strip():
        raise ValueError(message)


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def number(value: Any, default: Any = None) -> Any:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else default


def document(value: Any, kind: str) -> dict[str, Any]:
    row = obj(value)
    sys = obj(row.get("sys"))
    result = {
        "id": nullish(sys.get("id"), ""),
        "type": kind,
        "version": nullish(sys.get("version"), nullish(sys.get("revision"), 0)),
        "publishedVersion": number(sys.get("publishedVersion")),
        "createdAt": sys.get("createdAt"),
        "updatedAt": sys.get("updatedAt"),
        "fields": obj(row.get("fields")),
    }
    if kind == "Entry":
        result["contentType"] = obj(obj(sys.get("contentType")).get("sys")).get("id")
    return result


def content_type(value: Any) -> dict[str, Any]:
    row = obj(value)
    fields = row.get("fields", [])
    return {
        "id": nullish(obj(row.get("sys")).get("id"), ""),
        "name": row.get("name") if isinstance(row.get("name"), str) else "",
        "displayField": row.get("displayField")
        if isinstance(row.get("displayField"), str)
        else None,
        "fields": [
            {
                **{
                    k: f.get(k) if isinstance(f.get(k), str) else "" for k in ("id", "name", "type")
                },
                "required": f.get("required") is True,
                "localized": f.get("localized") is True,
            }
            for f in map(obj, fields)
        ]
        if isinstance(fields, list)
        else [],
    }


class Port(Protocol):
    async def create_asset(self, input: t.CreateAssetInput) -> t.AssetDTO: ...
    async def create_entry(self, input: t.CreateEntryInput) -> t.EntryDTO: ...
    async def delete_entry(self, input: t.DeleteEntryInput) -> t.DeleteEntryResult: ...
    async def get_assets(self, input: t.GetAssetsInput) -> t.AssetCollection: ...
    async def get_content_types(self, input: t.GetContentTypesInput) -> t.ContentTypeCollection: ...
    async def get_entries(self, input: t.GetEntriesInput) -> t.EntryCollection: ...
    async def get_entry(self, input: t.GetEntryInput) -> t.EntryDTO: ...
    async def publish_asset(self, input: t.PublishAssetInput) -> t.AssetDTO: ...
    async def publish_entry(self, input: t.PublishEntryInput) -> t.EntryDTO: ...
    async def unpublish_entry(self, input: t.UnpublishEntryInput) -> t.EntryDTO: ...
    async def update_entry(self, input: t.UpdateEntryInput) -> t.EntryDTO: ...


@dataclass(frozen=True)
class Deps:
    contentful: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.cda = HttpClient(
            http,
            lambda: self._base("cdn.contentful.com"),
            auth=lambda: self._auth(False),
            label="Contentful CDA",
        )
        self.cma = HttpClient(
            http,
            lambda: self._base("api.contentful.com"),
            auth=lambda: self._auth(True),
            label="Contentful CMA",
        )

    def _base(self, host: str) -> str:
        return (
            "https://"
            + host
            + "/spaces/"
            + enc(required(self.env, "CONTENTFUL_SPACE_ID"))
            + "/environments/"
            + enc(self.env.get("CONTENTFUL_ENVIRONMENT") or "master")
        )

    def _auth(self, management: bool) -> dict[str, str]:
        result = {
            "authorization": "Bearer "
            + required(self.env, "CONTENTFUL_CMA_TOKEN" if management else "CONTENTFUL_CDA_TOKEN")
        }
        result["content-type" if management else "accept"] = (
            "application/vnd.contentful.management.v1+json" if management else "application/json"
        )
        return result

    async def _collection(
        self, kind: str, input: Mapping[str, Any], management: bool = False
    ) -> Any:
        params = input.get("query", {})
        suffix = "&".join(
            enc(k) + "=" + enc(js_string(v)) for k, v in params.items() if v is not None
        )
        row = await (self.cma if management else self.cda).call(
            "/" + kind + ("?" + suffix if suffix else "")
        )
        mapper = (
            content_type
            if kind == "content_types"
            else lambda v: document(v, "Entry" if kind == "entries" else "Asset")
        )
        result = {key: number(row.get(key), 0) for key in ("total", "skip", "limit")}
        result["items"] = (
            [mapper(item) for item in row.get("items", [])]
            if isinstance(row.get("items"), list)
            else []
        )
        assert_json_limit("contentful." + kind, result, 4 * 1024 * 1024 - 1)
        return result

    async def get_entries(self, input: t.GetEntriesInput) -> t.EntryCollection:
        return cast(t.EntryCollection, await self._collection("entries", input))

    async def get_assets(self, input: t.GetAssetsInput) -> t.AssetCollection:
        return cast(t.AssetCollection, await self._collection("assets", input))

    async def get_content_types(self, input: t.GetContentTypesInput) -> t.ContentTypeCollection:
        return cast(t.ContentTypeCollection, await self._collection("content_types", input, True))

    async def get_entry(self, input: t.GetEntryInput) -> t.EntryDTO:
        nonempty(input["id"], "contentful.getEntry requires a nonempty id.")
        return cast(
            t.EntryDTO, document(await self.cma.call("/entries/" + enc(input["id"])), "Entry")
        )

    async def create_entry(self, input: t.CreateEntryInput) -> t.EntryDTO:
        nonempty(input["contentType"], "contentful.createEntry requires a contentType id.")
        id = input.get("entryId")
        row = await self.cma.call(
            "/entries" + ("/" + enc(id) if id else ""),
            method="PUT" if id else "POST",
            headers={"x-contentful-content-type": input["contentType"]},
            body={"fields": input["fields"]},
        )
        return cast(t.EntryDTO, document(row, "Entry"))

    async def update_entry(self, input: t.UpdateEntryInput) -> t.EntryDTO:
        nonempty(input["id"], "contentful.updateEntry requires a nonempty id.")
        row = await self.cma.call(
            "/entries/" + enc(input["id"]),
            method="PUT",
            headers={"x-contentful-version": js_string(input["version"])},
            body={"fields": input["fields"]},
        )
        return cast(t.EntryDTO, document(row, "Entry"))

    async def _publish(self, input: Mapping[str, Any], kind: str, method: str) -> Any:
        nonempty(input["id"], "contentful publishing requires a nonempty id.")
        row = await self.cma.call(
            "/" + kind + "/" + enc(input["id"]) + "/published",
            method=method,
            headers={"x-contentful-version": js_string(input["version"])},
        )
        return document(row, "Entry" if kind == "entries" else "Asset")

    async def publish_entry(self, input: t.PublishEntryInput) -> t.EntryDTO:
        return cast(t.EntryDTO, await self._publish(input, "entries", "PUT"))

    async def unpublish_entry(self, input: t.UnpublishEntryInput) -> t.EntryDTO:
        return cast(t.EntryDTO, await self._publish(input, "entries", "DELETE"))

    async def publish_asset(self, input: t.PublishAssetInput) -> t.AssetDTO:
        return cast(t.AssetDTO, await self._publish(input, "assets", "PUT"))

    async def delete_entry(self, input: t.DeleteEntryInput) -> t.DeleteEntryResult:
        nonempty(input["id"], "contentful.deleteEntry requires a nonempty id.")
        try:
            await self.cma.call(
                "/entries/" + enc(input["id"]), method="DELETE", response_type="text"
            )
        except ApiError as error:
            if error.status != 404:
                raise
        return {"id": input["id"], "deleted": True}

    async def create_asset(self, input: t.CreateAssetInput) -> t.AssetDTO:
        file = input["fields"].get("file")
        if not isinstance(file, dict):
            raise ValueError(
                "contentful.createAsset requires fields.file to be a locale-keyed object"
            )
        id = input.get("assetId")
        row = await self.cma.call(
            "/assets" + ("/" + enc(id) if id else ""),
            method="PUT" if id else "POST",
            body={"fields": input["fields"]},
        )
        for locale in input.get("processLocales", list(file)):
            id = row["sys"]["id"]
            await self.cma.call(
                "/assets/" + enc(id) + "/files/" + enc(locale) + "/process",
                method="PUT",
                headers={"x-contentful-version": js_string(row["sys"].get("version", 0))},
                response_type="text",
            )
            row = await self.cma.call("/assets/" + enc(id))
        return cast(t.AssetDTO, document(row, "Asset"))


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(contentful=Client(http))


ContentfulPort = Port
ContentfulClient = Client
ContentfulDeps = Deps
