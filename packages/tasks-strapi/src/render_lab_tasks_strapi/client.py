"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.bounded import MAX_BINARY_BYTES, assert_byte_limit, assert_json_limit
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    loads_json,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def qs(value: Any) -> str:
    pairs: list[str] = []

    def walk(key: str, item: Any) -> None:
        if item is None:
            return
        if isinstance(item, (dict, list)):
            children = item.items() if isinstance(item, dict) else enumerate(item)
            for child, sub in children:
                walk(f"{key}[{child}]" if key else str(child), sub)
        else:
            pairs.append(enc(key) + "=" + enc(js_string(item)))

    walk("", value)
    return "?" + "&".join(pairs) if pairs else ""


def media(value: Any) -> t.MediaFile:
    row = obj(value)

    def text(key: str, default: Any = None) -> Any:
        return row.get(key) if isinstance(row.get(key), str) else default

    def number(key: str, default: Any = None) -> Any:
        value = row.get(key)
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else default

    return {
        "id": number("id", 0),
        "name": text("name", ""),
        "url": text("url", ""),
        "mime": text("mime"),
        "size": number("size"),
        "alternativeText": text("alternativeText"),
        "caption": text("caption"),
    }


class Port(Protocol):
    async def create(self, input: t.CreateInput) -> t.WriteResult: ...
    async def delete(self, input: t.DeleteInput) -> t.DeleteResult: ...
    async def delete_media(self, input: t.DeleteMediaInput) -> t.MediaFile: ...
    async def find(self, input: t.FindInput) -> t.FindResult: ...
    async def find_media(self, input: t.FindMediaInput) -> list[t.MediaFile]: ...
    async def find_one(self, input: t.FindOneInput) -> t.FindOneResult: ...
    async def update(self, input: t.UpdateInput) -> t.WriteResult: ...
    async def upload(self, input: t.UploadInput) -> list[t.MediaFile]: ...


@dataclass(frozen=True)
class Deps:
    strapi: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(
            http,
            lambda: required(self.env, "STRAPI_URL").rstrip("/"),
            auth=self._auth,
            label="Strapi",
        )

    def _auth(self) -> dict[str, str]:
        return {
            "authorization": "Bearer " + required(self.env, "STRAPI_API_TOKEN"),
            "accept": "application/json",
        }

    def _path(self, input: Mapping[str, Any], single: bool = False) -> str:
        key = "documentId" if single else "pluralApiId"
        if not input[key].strip():
            raise ValueError("strapi requires a nonempty " + key)
        path = "/api/" + enc(input["pluralApiId"])
        if single:
            path += "/" + enc(input["documentId"])
        return path + qs(input.get("query", {}))

    async def find(self, input: t.FindInput) -> t.FindResult:
        row = await self.api.call(self._path(input))
        result: t.FindResult = {
            "data": [obj(d) for d in row.get("data", [])]
            if isinstance(row.get("data"), list)
            else [],
            "meta": obj(row.get("meta")),
        }
        assert_json_limit("strapi.find", result, 4 * 1024 * 1024 - 1)
        return result

    async def find_one(self, input: t.FindOneInput) -> t.FindOneResult:
        row = await self.api.call(self._path(input, True))
        result: t.FindOneResult = {
            "data": None if row.get("data") is None else obj(row["data"]),
            "meta": obj(row.get("meta")),
        }
        assert_json_limit("strapi.findOne", result, 4 * 1024 * 1024 - 1)
        return result

    async def create(self, input: t.CreateInput) -> t.WriteResult:
        row = await self.api.call(self._path(input), method="POST", body={"data": input["data"]})
        return {"data": obj(row.get("data")), "meta": obj(row.get("meta"))}

    async def update(self, input: t.UpdateInput) -> t.WriteResult:
        row = await self.api.call(
            self._path(input, True), method="PUT", body={"data": input["data"]}
        )
        return {"data": obj(row.get("data")), "meta": obj(row.get("meta"))}

    async def delete(self, input: t.DeleteInput) -> t.DeleteResult:
        await self.api.call(self._path(input, True), method="DELETE", response_type="text")
        return {"documentId": input["documentId"], "deleted": True}

    async def upload(self, input: t.UploadInput) -> list[t.MediaFile]:
        if not input["filename"].strip():
            raise ValueError("strapi.upload requires a filename.")
        data = base64.b64decode(input["base64"])
        assert_byte_limit("strapi.upload content", data, MAX_BINARY_BYTES)
        ref = input.get("ref")
        fields = (
            {"ref": ref["uid"], "refId": ref["documentId"], "field": ref["field"]} if ref else {}
        )
        response = await self.http.post(
            required(self.env, "STRAPI_URL").rstrip("/") + "/api/upload",
            headers=self._auth(),
            data=fields,
            files={"files": (input["filename"], data, input["contentType"])},
        )
        if not response.is_success:
            raise ApiError(response.status_code, f"Strapi upload failed: {response.status_code}")
        rows = loads_json((response).content)
        return [media(row) for row in rows] if isinstance(rows, list) else []

    async def find_media(self, input: t.FindMediaInput) -> list[t.MediaFile]:
        rows = await self.api.call("/api/upload/files" + qs(input.get("query", {})))
        result = [media(row) for row in rows] if isinstance(rows, list) else []
        assert_json_limit("strapi.findMedia", result, 4 * 1024 * 1024 - 1)
        return result

    async def delete_media(self, input: t.DeleteMediaInput) -> t.MediaFile:
        return media(await self.api.call("/api/upload/files/" + enc(input["id"]), method="DELETE"))


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(strapi=Client(http))


StrapiPort = Port
StrapiClient = Client
StrapiDeps = Deps
