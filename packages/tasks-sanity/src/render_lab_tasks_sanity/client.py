"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.bounded import MAX_BINARY_BYTES, assert_byte_limit, assert_json_limit
from render_lab_tasks_core.http import HttpClient, enc, pick, query, required

from . import types as t


def document(value: Any) -> t.SanityDocument:
    if not isinstance(value, dict):
        raise ValueError("Sanity returned a non-object where a document was expected.")
    return cast(t.SanityDocument, value)


def deleted_ids(row: Any) -> list[str]:
    return [r["id"] for r in row.get("results", [])]


class Port(Protocol):
    async def create_document(self, input: t.CreateDocumentInput) -> t.SanityDocument: ...
    async def delete_asset(self, input: t.DeleteAssetInput) -> t.DeleteResult: ...
    async def delete_by_query(self, input: t.DeleteByQueryInput) -> t.DeleteResult: ...
    async def delete_document(self, input: t.DeleteDocumentInput) -> t.DeleteResult: ...
    async def get_document(self, input: t.GetDocumentInput) -> t.SanityDocument | None: ...
    async def get_documents(self, input: t.GetDocumentsInput) -> t.GetDocumentsResult: ...
    async def mutate(self, input: t.MutateInput) -> t.MutateResult: ...
    async def patch_document(self, input: t.PatchDocumentInput) -> t.SanityDocument: ...
    async def query(self, input: t.QueryInput) -> t.QueryResult: ...
    async def upload_asset(self, input: t.UploadAssetInput) -> t.AssetDTO: ...


@dataclass(frozen=True)
class Deps:
    sanity: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            self._base,
            auth=lambda: {"authorization": "Bearer " + required(self.env, "SANITY_API_TOKEN")},
            label="Sanity",
        )

    def _base(self) -> str:
        project = required(self.env, "SANITY_PROJECT_ID")
        version = self.env.get("SANITY_API_VERSION") or "v2025-02-19"
        return "https://" + project + ".api.sanity.io/" + version

    def _data(self, operation: str) -> str:
        return "/data/" + operation + "/" + enc(required(self.env, "SANITY_DATASET"))

    async def query(self, input: t.QueryInput) -> t.QueryResult:
        row = await self.api.call(
            self._data("query"),
            method="POST",
            body={"query": input["query"], "params": input.get("params", {})},
        )
        result = row.get("result")
        assert_json_limit("sanity.query", result, 4 * 1024 * 1024 - 1)
        return {"result": result}

    async def get_document(self, input: t.GetDocumentInput) -> t.SanityDocument | None:
        row = await self.api.call(self._data("doc") + "/" + enc(input["id"]))
        docs = row.get("documents", [])
        return document(docs[0]) if docs else None

    async def get_documents(self, input: t.GetDocumentsInput) -> t.GetDocumentsResult:
        ids = input["ids"]
        if not ids:
            raise ValueError("sanity.getDocuments requires at least one id.")
        if len(ids) > 1000:
            raise ValueError(
                "sanity.getDocuments accepts at most 1000 ids per call; "
                f"got {len(ids)}. Split the batch."
            )
        row = await self.api.call(self._data("doc") + "/" + ",".join(enc(id) for id in ids))
        indexed = {d["_id"]: document(d) for d in row.get("documents", [])}
        documents = [indexed.get(id) for id in ids]
        assert_json_limit("sanity.getDocuments", documents, 4 * 1024 * 1024 - 1)
        return {"documents": documents}

    async def _mutate(self, mutations: Any) -> Any:
        return await self.api.call(
            self._data("mutate") + "?returnIds=true&returnDocuments=true&visibility=sync",
            method="POST",
            body={"mutations": mutations},
        )

    async def create_document(self, input: t.CreateDocumentInput) -> t.SanityDocument:
        doc = input["document"]
        mode = input.get("mode", "createOrReplace")
        if not isinstance(doc.get("_type"), str) or doc["_type"] == "":
            raise ValueError(
                "sanity.createDocument requires the document to include a string `_type`."
            )
        if mode == "create" and not isinstance(doc.get("_id"), str):
            raise ValueError(
                "sanity.createDocument with mode 'create' requires a caller-supplied "
                "`_id` so the write stays identifiable under retry; use 'createOrReplace'"
                " or 'createIfNotExists' otherwise."
            )
        row = await self._mutate([{mode: doc}])
        return document(row["results"][0]["document"])

    async def patch_document(self, input: t.PatchDocumentInput) -> t.SanityDocument:
        operations = pick(input, "set", "setIfMissing", "unset", "inc", "dec")
        if not operations:
            raise ValueError(
                "sanity.patchDocument requires at least one of set/setIfMissing/unset/inc/dec."
            )
        operations["id"] = input["id"]
        if input.get("ifRevisionId"):
            operations["ifRevisionID"] = input["ifRevisionId"]
        row = await self._mutate([{"patch": operations}])
        return document(row["results"][0]["document"])

    async def delete_document(self, input: t.DeleteDocumentInput) -> t.DeleteResult:
        row = await self._mutate([{"delete": {"id": input["id"]}}])
        return {"deletedIds": deleted_ids(row)}

    async def delete_asset(self, input: t.DeleteAssetInput) -> t.DeleteResult:
        row = await self._mutate([{"delete": {"id": input["id"]}}])
        return {"deletedIds": deleted_ids(row)}

    async def delete_by_query(self, input: t.DeleteByQueryInput) -> t.DeleteResult:
        if not input["query"].strip():
            raise ValueError("sanity.deleteByQuery requires a nonempty GROQ query.")
        row = await self._mutate(
            [{"delete": {"query": input["query"], "params": input.get("params", {})}}]
        )
        return {"deletedIds": deleted_ids(row)}

    async def mutate(self, input: t.MutateInput) -> t.MutateResult:
        if not input["mutations"]:
            raise ValueError("sanity.mutate requires at least one mutation.")
        row = await self._mutate(input["mutations"])
        return {
            "transactionId": row["transactionId"],
            "results": [
                {"id": r["id"], "operation": r["operation"]} for r in row.get("results", [])
            ],
        }

    async def upload_asset(self, input: t.UploadAssetInput) -> t.AssetDTO:
        data = base64.b64decode(input["base64"])
        assert_byte_limit("sanity.uploadAsset content", data, MAX_BINARY_BYTES)
        path = (
            "/assets/"
            + ("images" if input["assetType"] == "image" else "files")
            + "/"
            + enc(required(self.env, "SANITY_DATASET"))
        )
        if input.get("filename"):
            path += "?" + query({"filename": input["filename"]})
        row = await self.api.call(
            path, method="POST", raw_body=data, headers={"content-type": input["contentType"]}
        )
        asset = row["document"]
        return {
            "_id": asset["_id"],
            "url": asset["url"],
            "assetType": input["assetType"],
            "contentType": asset.get("mimeType"),
            "size": asset.get("size"),
            "originalFilename": asset.get("originalFilename"),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(sanity=Client(http))


SanityPort = Port
SanityClient = Client
SanityDeps = Deps
