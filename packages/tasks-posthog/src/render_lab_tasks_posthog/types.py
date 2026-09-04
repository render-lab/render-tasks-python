"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type JsonValue = str | float | bool | None | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]


class CaptureInput(TypedDict):
    event: str
    distinctId: str
    properties: NotRequired[JsonObject]
    timestamp: NotRequired[str]
    eventId: NotRequired[str]


class CaptureBatchInput(TypedDict):
    events: list[CaptureInput]


class IngestionResult(TypedDict):
    accepted: Literal[True]
    eventCount: float


class IdentifyInput(TypedDict):
    distinctId: str
    properties: JsonObject
    propertiesSetOnce: NotRequired[JsonObject]
    eventId: NotRequired[str]


class GroupIdentifyInput(TypedDict):
    groupType: str
    groupKey: str
    properties: JsonObject
    eventId: NotRequired[str]


class EvaluateFlagsInput(TypedDict):
    distinctId: str
    groups: NotRequired[dict[str, str]]
    personProperties: NotRequired[JsonObject]
    groupProperties: NotRequired[dict[str, JsonObject]]


class FlagEvaluationDTO(TypedDict):
    key: str
    enabled: bool
    variant: str | bool | None
    reason: str | None


class EvaluateFlagsResult(TypedDict):
    flags: list[FlagEvaluationDTO]


class FeatureFlagDTO(TypedDict):
    id: float
    key: str
    name: str
    active: bool
    filters: JsonObject
    rolloutPercentage: float | None


class CreateFeatureFlagInput(TypedDict):
    key: str
    name: str
    active: NotRequired[bool]
    filters: NotRequired[JsonObject]
    rolloutPercentage: NotRequired[float]


class UpdateFeatureFlagInput(TypedDict):
    flagId: float
    name: NotRequired[str]
    active: NotRequired[bool]
    filters: NotRequired[JsonObject]
    rolloutPercentage: NotRequired[float | None]


class RunQueryInput(TypedDict):
    query: JsonObject
    clientQueryId: str
    name: NotRequired[str]
    maxResultBytes: NotRequired[float]


class QueryRunDTO(TypedDict):
    queryId: str
    complete: bool
    error: bool
    errorMessage: str | None


class AwaitQueryInput(TypedDict):
    queryId: str
    maxResultBytes: NotRequired[float]


class QueryResultDTO(TypedDict):
    queryId: str
    error: bool
    errorMessage: str | None
    complete: Literal[True]
    results: JsonValue
    byteCount: float


class CreateExportInput(TypedDict):
    exportFormat: Literal["csv"] | Literal["xlsx"]
    insightId: NotRequired[float]
    dashboardId: NotRequired[float]
    query: NotRequired[JsonObject]


class ExportRunDTO(TypedDict):
    exportId: str
    status: Literal["pending"] | Literal["running"] | Literal["completed"] | Literal["failed"]


class AwaitExportInput(TypedDict):
    exportId: str


class ExportResultDTO(TypedDict):
    exportId: str
    status: Literal["completed"]
    downloadUrl: str


class CreateAnnotationInput(TypedDict):
    content: str
    dateMarker: NotRequired[str]
    scope: NotRequired[Literal["project"] | Literal["organization"]]
    dashboardItemId: NotRequired[float]


class AnnotationDTO(TypedDict):
    id: float
    content: str
    dateMarker: str
    scope: str
