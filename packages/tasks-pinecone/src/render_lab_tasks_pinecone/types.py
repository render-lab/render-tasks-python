"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class SearchInputValueVariant2(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    id: str
    topK: float
    filter: NotRequired[JsonObject]
    includeValues: NotRequired[bool]
    includeMetadata: NotRequired[bool]


class SearchInputValueVariant1(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    vector: list[float]
    topK: float
    filter: NotRequired[JsonObject]
    includeValues: NotRequired[bool]
    includeMetadata: NotRequired[bool]


class DeleteVectorsInputValueVariant3(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    filter: JsonObject


class DeleteVectorsInputValueVariant2(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    deleteAll: Literal[True]


class DeleteVectorsInputValueVariant1(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    ids: list[str]


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]

type PineconeMetric = Literal["cosine"] | Literal["dotproduct"] | Literal["euclidean"]

type PineconeCloud = Literal["aws"] | Literal["gcp"] | Literal["azure"]

type IndexStatus = (
    Literal["Initializing"]
    | Literal["ScalingUp"]
    | Literal["ScalingDown"]
    | Literal["Ready"]
    | Literal["Terminating"]
    | Literal["Unknown"]
)

type ImportStatus = (
    Literal["Pending"]
    | Literal["InProgress"]
    | Literal["Completed"]
    | Literal["Failed"]
    | Literal["Cancelled"]
    | Literal["Unknown"]
)


class MetadataFieldSchema(TypedDict):
    filterable: Literal[True]


class MetadataSchema(TypedDict):
    fields: dict[str, MetadataFieldSchema]


class ProvisionIndexInput(TypedDict):
    name: str
    dimension: float
    metric: PineconeMetric
    cloud: PineconeCloud
    region: str
    deletionProtection: NotRequired[Literal["enabled"] | Literal["disabled"]]
    tags: NotRequired[dict[str, str]]


class IndexDTO(TypedDict):
    name: str
    host: str
    dimension: float
    metric: PineconeMetric
    cloud: PineconeCloud | None
    region: str | None
    status: IndexStatus
    ready: bool


class DeleteIndexInput(TypedDict):
    name: str


class DeleteIndexResult(TypedDict):
    name: str
    deleted: Literal[True]


class CreateNamespaceInput(TypedDict):
    indexName: str
    name: str
    schema: NotRequired[MetadataSchema]


class NamespaceDTO(TypedDict):
    name: str
    recordCount: float | None
    schema: MetadataSchema | None


class ListNamespacesInput(TypedDict):
    indexName: str
    prefix: NotRequired[str]
    limit: NotRequired[float]
    paginationToken: NotRequired[str]


class ListNamespacesResult(TypedDict):
    namespaces: list[NamespaceDTO]
    nextPaginationToken: str | None
    totalCount: float | None


class DeleteNamespaceInput(TypedDict):
    indexName: str
    name: str


class DeleteNamespaceResult(TypedDict):
    indexName: str
    name: str
    deleted: Literal[True]


class SparseValues(TypedDict):
    indices: list[float]
    values: list[float]


class VectorDTO(TypedDict):
    id: str
    values: list[float]
    sparseValues: NotRequired[SparseValues]
    metadata: NotRequired[JsonObject]


class UpsertVectorsInput(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    vectors: list[VectorDTO]


class UpsertVectorsResult(TypedDict):
    upsertedCount: float


class FetchVectorsInput(TypedDict):
    indexName: str
    namespace: NotRequired[str]
    ids: list[str]


class FetchVectorsResult(TypedDict):
    namespace: str
    vectors: dict[str, VectorDTO]


type DeleteVectorsInput = (
    DeleteVectorsInputValueVariant1
    | DeleteVectorsInputValueVariant2
    | DeleteVectorsInputValueVariant3
)


class DeleteVectorsResult(TypedDict):
    deleted: Literal[True]


type SearchInput = SearchInputValueVariant1 | SearchInputValueVariant2


class SearchMatchDTO(TypedDict):
    id: str
    score: float
    values: NotRequired[list[float]]
    metadata: NotRequired[JsonObject]


class SearchResult(TypedDict):
    namespace: str
    matches: list[SearchMatchDTO]


class StartImportInput(TypedDict):
    indexName: str
    uri: str
    errorMode: NotRequired[Literal["abort"] | Literal["continue"]]
    integration: NotRequired[str]


class ImportDTO(TypedDict):
    id: str
    uri: str
    status: ImportStatus
    createdAt: str | None
    finishedAt: str | None
    percentComplete: float | None
    error: str | None


class AwaitImportInput(TypedDict):
    indexName: str
    importId: str


class CancelImportInput(TypedDict):
    indexName: str
    importId: str


class CancelImportResult(TypedDict):
    indexName: str
    importId: str
    cancelled: Literal[True]
