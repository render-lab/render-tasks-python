"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type SnowflakeTokenType = (
    Literal["OAUTH"] | Literal["KEYPAIR_JWT"] | Literal["PROGRAMMATIC_ACCESS_TOKEN"]
)

type SnowflakeBindingType = (
    Literal["TEXT"]
    | Literal["FIXED"]
    | Literal["REAL"]
    | Literal["BOOLEAN"]
    | Literal["DATE"]
    | Literal["TIME"]
    | Literal["TIMESTAMP_LTZ"]
    | Literal["TIMESTAMP_NTZ"]
    | Literal["TIMESTAMP_TZ"]
)


class SnowflakeBinding(TypedDict):
    type: SnowflakeBindingType
    value: str | None


class StatementContext(TypedDict):
    database: NotRequired[str]
    schema: NotRequired[str]
    warehouse: NotRequired[str]
    role: NotRequired[str]


class StatementInput(StatementContext):
    statement: str
    requestId: str
    bindings: NotRequired[list[SnowflakeBinding]]
    timeoutSeconds: NotRequired[float]


class QueryInput(StatementInput):
    maxRows: NotRequired[float]


class ExecuteInput(StatementInput):
    pass


class SnowflakeColumn(TypedDict):
    name: str
    type: str
    nullable: bool
    precision: float | None
    scale: float | None


class SnowflakePartition(TypedDict):
    index: float
    rowCount: float
    uncompressedSize: float


class StatementRef(TypedDict):
    statementHandle: str
    requestId: str


class StatementResult(StatementRef):
    status: Literal["succeeded"]
    columns: list[SnowflakeColumn]
    rows: list[list[str | None]]
    partitions: list[SnowflakePartition]
    partition: float


class ExecuteResult(StatementRef):
    status: Literal["succeeded"] | Literal["running"]
    affectedRows: float | None


class InsertRowsInput(StatementContext):
    table: str
    columns: list[str]
    rows: list[list[str | float | bool | None]]
    requestId: str


class InsertRowsResult(StatementRef):
    insertedRows: float | None


class ExecuteManyInput(StatementContext):
    statements: list[str]
    requestId: str
    timeoutSeconds: NotRequired[float]


class ExecuteManyResult(StatementRef):
    statementHandles: list[str]


class SubmitStatementInput(StatementInput):
    pass


type StatementStatus = (
    Literal["running"] | Literal["succeeded"] | Literal["failed"] | Literal["canceled"]
)


class GetStatementStatusInput(TypedDict):
    statementHandle: str
    requestId: str


class StatementStatusResult(StatementRef):
    status: StatementStatus
    code: str | None
    message: str | None


class AwaitStatementInput(GetStatementStatusInput):
    pass


class GetStatementResultsInput(GetStatementStatusInput):
    partition: NotRequired[float]
    maxBytes: NotRequired[float]


class CancelStatementInput(GetStatementStatusInput):
    pass


class CancelStatementResult(StatementRef):
    canceled: Literal[True]
