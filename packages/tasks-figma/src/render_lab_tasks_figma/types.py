"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict


class FigmaFile(TypedDict):
    name: str
    lastModified: str
    version: str
    documentName: str


class GetFileInput(TypedDict):
    fileKey: str


class ExportFrameInput(TypedDict):
    fileKey: str
    nodeId: str
    format: NotRequired[Literal["png"] | Literal["svg"] | Literal["jpg"] | Literal["pdf"]]
    scale: NotRequired[float]


class ExportFrameResult(TypedDict):
    nodeId: str
    url: str
    format: str


class ListCommentsInput(TypedDict):
    fileKey: str


class FigmaComment(TypedDict):
    id: str
    message: str
    user: str
    createdAt: str
    resolved: bool


type FigmaClientMeta = dict[str, Any]


class PostCommentInput(TypedDict):
    fileKey: str
    message: str
    clientMeta: NotRequired[FigmaClientMeta]


class FigmaNode(TypedDict):
    id: str
    name: str
    type: str


class GetFileNodesInput(TypedDict):
    fileKey: str
    ids: list[str]


class GetFileNodesResult(TypedDict):
    nodes: list[FigmaNode]


class GetComponentsInput(TypedDict):
    fileKey: str


class FigmaComponent(TypedDict):
    key: str
    name: str
    nodeId: str
    description: str


class GetStylesInput(TypedDict):
    fileKey: str


class FigmaStyle(TypedDict):
    key: str
    name: str
    styleType: str


class GetVersionsInput(TypedDict):
    fileKey: str


class FigmaVersion(TypedDict):
    id: str
    label: str
    createdAt: str
    user: str
