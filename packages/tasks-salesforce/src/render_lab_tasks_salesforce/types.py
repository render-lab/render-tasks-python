"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type Json = str | float | bool | None | list[Json] | dict[str, Json]

type JsonObject = dict[str, Json]


class SalesforceRecord(TypedDict):
    id: str
    object: str
    fields: JsonObject


class GetRecordInput(TypedDict):
    object: str
    recordId: str
    fields: NotRequired[list[str]]


class QueryRecordsInput(TypedDict):
    soql: NotRequired[str]
    nextRecordsUrl: NotRequired[str]


class QueryRecordsResult(TypedDict):
    records: list[SalesforceRecord]
    totalSize: float
    done: bool
    nextRecordsUrl: str | None


class CreateRecordInput(TypedDict):
    object: str
    fields: JsonObject


class RecordMutationResult(TypedDict):
    id: str
    object: str
    created: bool


class UpdateRecordInput(TypedDict):
    object: str
    recordId: str
    fields: JsonObject


class UpdateRecordResult(TypedDict):
    id: str
    object: str
    updated: Literal[True]


class UpsertRecordInput(TypedDict):
    object: str
    externalIdField: str
    externalId: str
    fields: JsonObject


class DeleteRecordInput(TypedDict):
    object: str
    recordId: str


class DeleteRecordResult(TypedDict):
    id: str
    object: str
    deleted: Literal[True]


type BulkJobKind = Literal["ingest"] | Literal["query"]

type BulkIngestOperation = (
    Literal["insert"] | Literal["update"] | Literal["upsert"] | Literal["delete"]
)

type BulkJobState = (
    Literal["Open"]
    | Literal["UploadComplete"]
    | Literal["InProgress"]
    | Literal["JobComplete"]
    | Literal["Aborted"]
    | Literal["Failed"]
)


class SubmitBulkIngestInput(TypedDict):
    object: str
    operation: BulkIngestOperation
    csv: str
    externalIdFieldName: NotRequired[str]
    lineEnding: NotRequired[Literal["LF"] | Literal["CRLF"]]
    columnDelimiter: NotRequired[
        Literal["BACKQUOTE"]
        | Literal["CARET"]
        | Literal["COMMA"]
        | Literal["PIPE"]
        | Literal["SEMICOLON"]
        | Literal["TAB"]
    ]


class SubmitBulkQueryInput(TypedDict):
    soql: str
    operation: NotRequired[Literal["query"] | Literal["queryAll"]]
    columnDelimiter: NotRequired[
        Literal["BACKQUOTE"]
        | Literal["CARET"]
        | Literal["COMMA"]
        | Literal["PIPE"]
        | Literal["SEMICOLON"]
        | Literal["TAB"]
    ]
    lineEnding: NotRequired[Literal["LF"] | Literal["CRLF"]]


class BulkJobRef(TypedDict):
    id: str
    kind: BulkJobKind
    state: BulkJobState


class GetBulkJobInput(TypedDict):
    jobId: str
    kind: BulkJobKind


class BulkJob(BulkJobRef):
    object: str | None
    operation: str
    createdAt: str | None
    processedRecords: float
    failedRecords: float
    errorMessage: str | None


class AwaitBulkJobInput(GetBulkJobInput):
    pass


type BulkResultType = (
    Literal["query"] | Literal["successful"] | Literal["failed"] | Literal["unprocessed"]
)


class GetBulkResultsInput(TypedDict):
    jobId: str
    kind: BulkJobKind
    resultType: BulkResultType
    locator: NotRequired[str]
    maxRecords: NotRequired[float]
    maxBytes: NotRequired[float]


class BulkResults(TypedDict):
    jobId: str
    resultType: BulkResultType
    csv: str
    nextLocator: str | None
    recordCount: float | None
    byteCount: float


class CancelBulkJobInput(GetBulkJobInput):
    pass


class CancelBulkJobResult(BulkJobRef):
    pass
