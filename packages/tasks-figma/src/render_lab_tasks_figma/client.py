"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, enc, nullish, query, required

from . import types as t


def to_comment(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": nullish(raw.get("id"), ""),
        "message": nullish(raw.get("message"), ""),
        "user": nullish((raw.get("user") or {}).get("handle"), ""),
        "createdAt": nullish(raw.get("created_at"), ""),
        "resolved": raw.get("resolved_at") is not None,
    }


class Port(Protocol):
    async def export_frame(self, input: t.ExportFrameInput) -> t.ExportFrameResult: ...
    async def get_components(self, input: t.GetComponentsInput) -> list[t.FigmaComponent]: ...
    async def get_file(self, input: t.GetFileInput) -> t.FigmaFile: ...
    async def get_file_nodes(self, input: t.GetFileNodesInput) -> t.GetFileNodesResult: ...
    async def get_styles(self, input: t.GetStylesInput) -> list[t.FigmaStyle]: ...
    async def get_versions(self, input: t.GetVersionsInput) -> list[t.FigmaVersion]: ...
    async def list_comments(self, input: t.ListCommentsInput) -> list[t.FigmaComment]: ...
    async def post_comment(self, input: t.PostCommentInput) -> t.FigmaComment: ...


@dataclass(frozen=True)
class Deps:
    figma: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://api.figma.com/v1",
            auth=lambda: {"X-Figma-Token": required(self.env, "FIGMA_TOKEN")},
            label="Figma API",
        )

    async def get_file(self, input: t.GetFileInput) -> Any:
        data = await self.http.call(f"/files/{enc(input['fileKey'])}")
        return {
            **{k: nullish(data.get(k), "") for k in ("name", "lastModified", "version")},
            "documentName": nullish((data.get("document") or {}).get("name"), ""),
        }

    async def export_frame(self, input: t.ExportFrameInput) -> Any:
        format = nullish(input.get("format"), "png")
        scale = nullish(input.get("scale"), 1)
        data = await self.http.call(
            f"/images/{enc(input['fileKey'])}?"
            + query({"ids": input["nodeId"], "format": format, "scale": scale})
        )
        if (data or {}).get("err"):
            raise RuntimeError(f"Figma image export failed: {data['err']}")
        url = ((data or {}).get("images") or {}).get(input["nodeId"])
        if not url:
            raise RuntimeError(f"Figma image export returned no url for node {input['nodeId']}")
        return {"nodeId": input["nodeId"], "url": url, "format": format}

    async def list_comments(self, input: t.ListCommentsInput) -> Any:
        data = await self.http.call(f"/files/{enc(input['fileKey'])}/comments")
        rows = (data or {}).get("comments")
        return [to_comment(row) for row in rows] if isinstance(rows, list) else []

    async def post_comment(self, input: t.PostCommentInput) -> Any:
        body: dict[str, Any] = {"message": input["message"]}
        if "clientMeta" in input:
            body["client_meta"] = input["clientMeta"]
        data = await self.http.call(
            f"/files/{enc(input['fileKey'])}/comments", method="POST", body=body
        )
        return to_comment(data or {})

    async def get_file_nodes(self, input: t.GetFileNodesInput) -> Any:
        data = await self.http.call(
            f"/files/{enc(input['fileKey'])}/nodes?" + query({"ids": ",".join(input["ids"])})
        )
        nodes = (data or {}).get("nodes") or {}
        result = []
        for id in input["ids"]:
            doc = (nodes.get(id) or {}).get("document")
            if doc is not None:
                result.append({k: nullish(doc.get(k), "") for k in ("id", "name", "type")})
        return {"nodes": result}

    async def get_components(self, input: t.GetComponentsInput) -> Any:
        data = await self.http.call(f"/files/{enc(input['fileKey'])}/components")
        rows = ((data or {}).get("meta") or {}).get("components")
        return (
            [
                {
                    "key": nullish(r.get("key"), ""),
                    "name": nullish(r.get("name"), ""),
                    "nodeId": nullish(r.get("node_id"), ""),
                    "description": nullish(r.get("description"), ""),
                }
                for r in rows
            ]
            if isinstance(rows, list)
            else []
        )

    async def get_styles(self, input: t.GetStylesInput) -> Any:
        data = await self.http.call(f"/files/{enc(input['fileKey'])}/styles")
        rows = ((data or {}).get("meta") or {}).get("styles")
        return (
            [
                {
                    "key": nullish(r.get("key"), ""),
                    "name": nullish(r.get("name"), ""),
                    "styleType": nullish(r.get("style_type"), ""),
                }
                for r in rows
            ]
            if isinstance(rows, list)
            else []
        )

    async def get_versions(self, input: t.GetVersionsInput) -> Any:
        data = await self.http.call(f"/files/{enc(input['fileKey'])}/versions")
        rows = (data or {}).get("versions")
        return (
            [
                {
                    "id": nullish(r.get("id"), ""),
                    "label": nullish(r.get("label"), ""),
                    "createdAt": nullish(r.get("created_at"), ""),
                    "user": nullish((r.get("user") or {}).get("handle"), ""),
                }
                for r in rows
            ]
            if isinstance(rows, list)
            else []
        )


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(figma=Client(http))


FigmaPort = Port
FigmaClient = Client
FigmaDeps = Deps
