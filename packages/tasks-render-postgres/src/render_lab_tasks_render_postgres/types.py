"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict

type JsonRow = dict[str, Any]


class Statement(TypedDict):
    sql: str
    params: NotRequired[list[Any]]


class QueryInput(TypedDict):
    sql: str
    params: NotRequired[list[Any]]


class QueryResult(TypedDict):
    rows: list[JsonRow]
    rowCount: float


class ExecuteInput(TypedDict):
    sql: str
    params: NotRequired[list[Any]]


class ExecuteResult(TypedDict):
    rowCount: float


class UpsertInput(TypedDict):
    table: str
    rows: list[JsonRow]
    conflictColumns: list[str]
    updateColumns: NotRequired[list[str]]


class UpsertResult(TypedDict):
    rowCount: float


class TransactionInput(TypedDict):
    statements: list[Statement]


class TransactionResult(TypedDict):
    rowCounts: list[float]


class Migration(TypedDict):
    name: str
    sql: str


class MigrateInput(TypedDict):
    migrations: list[Migration]


class MigrateResult(TypedDict):
    applied: list[str]


class SetupVectorStoreInput(TypedDict):
    table: str
    dimensions: float
    index: NotRequired[Literal["hnsw"] | Literal["ivfflat"] | Literal["none"]]


class SetupVectorStoreResult(TypedDict):
    table: str
    extensionReady: bool
    tableCreated: bool
    indexCreated: bool


class VectorRowInput(TypedDict):
    id: str
    content: NotRequired[str | None]
    metadata: NotRequired[dict[str, Any] | None]
    embedding: list[float]


class UpsertVectorsInput(TypedDict):
    table: str
    rows: list[VectorRowInput]


class UpsertVectorsResult(TypedDict):
    table: str
    upserted: float


class SearchVectorsInput(TypedDict):
    table: str
    embedding: list[float]
    limit: NotRequired[float]
    maxDistance: NotRequired[float]
    filter: NotRequired[dict[str, Any]]


class VectorSearchRow(TypedDict):
    id: str
    content: str | None
    metadata: dict[str, Any] | None
    similarity: float


class SearchVectorsResult(TypedDict):
    rows: list[VectorSearchRow]


class DeleteVectorsInput(TypedDict):
    table: str
    ids: NotRequired[list[str]]
    filter: NotRequired[dict[str, Any]]


class DeleteVectorsResult(TypedDict):
    table: str
    deleted: float
