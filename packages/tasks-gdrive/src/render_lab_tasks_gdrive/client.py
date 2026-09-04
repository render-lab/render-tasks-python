"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.bounded import MAX_TEXT_BYTES, assert_byte_limit
from render_lab_tasks_core.google_auth import GoogleAccessToken
from render_lab_tasks_core.http import HttpClient, enc, nullish, pick, query

from . import types as t


def drive_file(row: Any) -> t.DriveFile:
    return {
        "id": nullish(row.get("id"), ""),
        "name": nullish(row.get("name"), ""),
        "mimeType": nullish(row.get("mimeType"), ""),
        "webViewLink": nullish(row.get("webViewLink"), ""),
    }


class Port(Protocol):
    async def copy(self, input: t.CopyInput) -> t.DriveFile: ...
    async def create_folder(self, input: t.CreateFolderInput) -> t.DriveFile: ...
    async def delete(self, input: t.DeleteInput) -> t.DeleteResult: ...
    async def download(self, input: t.DownloadInput) -> t.DownloadResult: ...
    async def export(self, input: t.ExportInput) -> t.ExportResult: ...
    async def get_file(self, input: t.GetFileInput) -> t.DriveFile: ...
    async def move(self, input: t.MoveInput) -> t.DriveFile: ...
    async def search(self, input: t.SearchInput) -> list[t.DriveFile]: ...
    async def share(self, input: t.ShareInput) -> t.ShareResult: ...
    async def upload(self, input: t.UploadInput) -> t.UploadResult: ...


@dataclass(frozen=True)
class Deps:
    gdrive: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.auth = GoogleAccessToken(http, self.env)
        self.api = HttpClient(
            http, "https://www.googleapis.com", auth=self.auth.headers, label="Google Drive"
        )

    async def upload(self, input: t.UploadInput) -> t.UploadResult:
        mime = input.get("mimeType", "text/plain")
        if "\r" in mime or "\n" in mime:
            raise ValueError("mimeType must not contain CR or LF")
        metadata: dict[str, Any] = {"name": input["name"], "mimeType": mime}
        if "parentId" in input:
            metadata["parents"] = [input["parentId"]]
        content = input["content"]
        assert_byte_limit("gdrive.upload content", content.encode(), MAX_TEXT_BYTES)
        boundary = "render-tasks-gdrive-boundary"
        if boundary in content:
            raise ValueError("content must not contain the multipart boundary")
        body = "\r\n".join(
            [
                "--" + boundary,
                "Content-Type: application/json; charset=UTF-8",
                "",
                json.dumps(metadata, ensure_ascii=False, separators=(",", ":")),
                "--" + boundary,
                "Content-Type: " + mime,
                "",
                content,
                "--" + boundary + "--",
            ]
        )
        data = await self.api.call(
            "/upload/drive/v3/files?uploadType=multipart&fields=id,webViewLink",
            method="POST",
            raw_body=body,
            headers={"content-type": "multipart/related; boundary=" + boundary},
        )
        return {
            "fileId": nullish(data.get("id"), ""),
            "webViewLink": nullish(data.get("webViewLink"), ""),
        }

    async def search(self, input: t.SearchInput) -> list[t.DriveFile]:
        params: dict[str, Any] = {
            "q": input["query"],
            "fields": "files(id,name,mimeType,webViewLink)",
        }
        if "limit" in input:
            params["pageSize"] = input["limit"]
        data = await self.api.call("/drive/v3/files?" + query(params))
        return [drive_file(row) for row in data.get("files", [])]

    async def export(self, input: t.ExportInput) -> t.ExportResult:
        content = await self.api.call(
            "/drive/v3/files/"
            + enc(input["fileId"])
            + "/export?"
            + query({"mimeType": input["mimeType"]}),
            response_type="text",
        )
        assert_byte_limit("gdrive.export content", content.encode(), MAX_TEXT_BYTES)
        return {"fileId": input["fileId"], "content": content}

    async def download(self, input: t.DownloadInput) -> t.DownloadResult:
        content = await self.api.call(
            "/drive/v3/files/" + enc(input["fileId"]) + "?alt=media", response_type="text"
        )
        assert_byte_limit("gdrive.download content", content.encode(), MAX_TEXT_BYTES)
        return {"fileId": input["fileId"], "content": content}

    async def get_file(self, input: t.GetFileInput) -> t.DriveFile:
        return drive_file(
            await self.api.call(
                "/drive/v3/files/" + enc(input["fileId"]) + "?fields=id,name,mimeType,webViewLink"
            )
        )

    async def share(self, input: t.ShareInput) -> t.ShareResult:
        row = await self.api.call(
            "/drive/v3/files/" + enc(input["fileId"]) + "/permissions",
            method="POST",
            body=pick(input, "role", "type", "emailAddress"),
        )
        return {
            "permissionId": nullish(row.get("id"), ""),
            "role": nullish(row.get("role"), ""),
            "type": nullish(row.get("type"), ""),
        }

    async def create_folder(self, input: t.CreateFolderInput) -> t.DriveFile:
        body: dict[str, Any] = {
            "name": input["name"],
            "mimeType": "application/vnd.google-apps.folder",
        }
        if "parentId" in input:
            body["parents"] = [input["parentId"]]
        return drive_file(
            await self.api.call(
                "/drive/v3/files?fields=id,name,mimeType,webViewLink", method="POST", body=body
            )
        )

    async def move(self, input: t.MoveInput) -> t.DriveFile:
        params = pick(input, "addParents", "removeParents")
        params["fields"] = "id,name,mimeType,webViewLink"
        return drive_file(
            await self.api.call(
                "/drive/v3/files/" + enc(input["fileId"]) + "?" + query(params), method="PATCH"
            )
        )

    async def copy(self, input: t.CopyInput) -> t.DriveFile:
        return drive_file(
            await self.api.call(
                "/drive/v3/files/"
                + enc(input["fileId"])
                + "/copy?fields=id,name,mimeType,webViewLink",
                method="POST",
                body=pick(input, "name"),
            )
        )

    async def delete(self, input: t.DeleteInput) -> t.DeleteResult:
        await self.api.call(
            "/drive/v3/files/" + enc(input["fileId"]), method="DELETE", response_type="text"
        )
        return {"id": input["fileId"], "deleted": True}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(gdrive=Client(http))


GdrivePort = Port
GdriveClient = Client
GdriveDeps = Deps
