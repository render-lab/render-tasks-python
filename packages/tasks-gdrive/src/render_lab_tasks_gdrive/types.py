"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class DriveFile(TypedDict):
    id: str
    name: str
    mimeType: str
    webViewLink: str


class UploadInput(TypedDict):
    name: str
    content: str
    mimeType: NotRequired[str]
    parentId: NotRequired[str]


class UploadResult(TypedDict):
    fileId: str
    webViewLink: str


class SearchInput(TypedDict):
    query: str
    limit: NotRequired[float]


class ExportInput(TypedDict):
    fileId: str
    mimeType: str


class ExportResult(TypedDict):
    fileId: str
    content: str


class GetFileInput(TypedDict):
    fileId: str


class DownloadInput(TypedDict):
    fileId: str


class DownloadResult(TypedDict):
    fileId: str
    content: str


class ShareInput(TypedDict):
    fileId: str
    role: str
    type: str
    emailAddress: NotRequired[str]


class ShareResult(TypedDict):
    permissionId: str
    role: str
    type: str


class CreateFolderInput(TypedDict):
    name: str
    parentId: NotRequired[str]


class MoveInput(TypedDict):
    fileId: str
    addParents: NotRequired[str]
    removeParents: NotRequired[str]


class CopyInput(TypedDict):
    fileId: str
    name: NotRequired[str]


class DeleteInput(TypedDict):
    fileId: str


class DeleteResult(TypedDict):
    id: str
    deleted: Literal[True]
