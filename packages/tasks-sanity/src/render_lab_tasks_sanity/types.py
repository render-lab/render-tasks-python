"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class MutateResultResultsItem(TypedDict):
    id: str
    operation: str


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]

type SanityDocument = JsonObject


class QueryInput(TypedDict):
    query: str
    params: NotRequired[JsonObject]


class QueryResult(TypedDict):
    result: JsonValue


class GetDocumentInput(TypedDict):
    id: str


class GetDocumentsInput(TypedDict):
    ids: list[str]


class GetDocumentsResult(TypedDict):
    documents: list[SanityDocument | None]


type CreateMode = Literal["create"] | Literal["createOrReplace"] | Literal["createIfNotExists"]


class CreateDocumentInput(TypedDict):
    document: JsonObject
    mode: NotRequired[CreateMode]


class PatchDocumentInput(TypedDict):
    id: str
    set: NotRequired[JsonObject]
    setIfMissing: NotRequired[JsonObject]
    unset: NotRequired[list[str]]
    inc: NotRequired[dict[str, float]]
    dec: NotRequired[dict[str, float]]
    ifRevisionId: NotRequired[str]


class DeleteDocumentInput(TypedDict):
    id: str


class DeleteResult(TypedDict):
    deletedIds: list[str]


class DeleteByQueryInput(TypedDict):
    query: str
    params: NotRequired[JsonObject]


type Mutation = JsonObject


class MutateInput(TypedDict):
    mutations: list[Mutation]


class MutateResult(TypedDict):
    transactionId: str
    results: list[MutateResultResultsItem]


class UploadAssetInput(TypedDict):
    assetType: Literal["image"] | Literal["file"]
    base64: str
    contentType: str
    filename: NotRequired[str]


class AssetDTO(TypedDict):
    _id: str
    url: str
    assetType: Literal["image"] | Literal["file"]
    contentType: str | None
    size: float | None
    originalFilename: str | None


class DeleteAssetInput(TypedDict):
    id: str
