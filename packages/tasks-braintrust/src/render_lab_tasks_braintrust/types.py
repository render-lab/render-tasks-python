"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]


class GateThresholds(TypedDict):
    minimumScores: NotRequired[dict[str, float]]
    maximumErrorRate: NotRequired[float]
    minimumReviewed: NotRequired[float]


class GateViolation(TypedDict):
    metric: str
    actual: float | None
    operator: Literal[">="] | Literal["<="]
    threshold: float


class DatasetDTO(TypedDict):
    id: str
    projectId: str
    name: str
    description: str | None


class EnsureDatasetInput(TypedDict):
    projectId: str
    name: str
    description: NotRequired[str]


class DatasetRowDTO(TypedDict):
    id: str
    input: JsonValue
    expected: NotRequired[JsonValue]
    metadata: NotRequired[JsonObject]
    tags: NotRequired[list[str]]


class UpsertDatasetRowsInput(TypedDict):
    datasetId: str
    rows: list[DatasetRowDTO]


class UpsertDatasetRowsResult(TypedDict):
    rowIds: list[str]


class ListDatasetRowsInput(TypedDict):
    datasetId: str
    limit: NotRequired[float]
    cursor: NotRequired[str]


class ListDatasetRowsResult(TypedDict):
    rows: list[DatasetRowDTO]
    nextCursor: str | None


class DeleteDatasetRowsInput(TypedDict):
    datasetId: str
    rowIds: list[str]


class DeleteDatasetRowsResult(TypedDict):
    deletedRowIds: list[str]


class SavedFunctionRef(TypedDict):
    functionId: str
    version: NotRequired[str]


class RunEvalInput(TypedDict):
    projectId: str
    datasetId: str
    task: SavedFunctionRef
    scores: list[SavedFunctionRef]
    experimentName: NotRequired[str]
    metadata: NotRequired[JsonObject]
    repoCommit: NotRequired[str]


class ScoreSummaryDTO(TypedDict):
    score: float | None
    diff: float | None
    improvements: float
    regressions: float


class MetricSummaryDTO(TypedDict):
    metric: float | None
    unit: str | None


class ExperimentSummaryDTO(TypedDict):
    projectName: str
    experimentName: str
    experimentId: str
    experimentUrl: str
    comparisonExperimentName: str | None
    scores: dict[str, ScoreSummaryDTO]
    metrics: dict[str, MetricSummaryDTO]


class ExperimentDTO(TypedDict):
    id: str
    projectId: str
    name: str
    description: str | None
    baseExperimentId: str | None


class EnsureExperimentInput(TypedDict):
    projectId: str
    name: str
    description: NotRequired[str]
    baseExperimentId: NotRequired[str]


class ExperimentResultRowDTO(TypedDict):
    id: str
    input: JsonValue
    output: JsonValue
    expected: NotRequired[JsonValue]
    scores: NotRequired[dict[str, float]]
    metrics: NotRequired[dict[str, float]]
    metadata: NotRequired[JsonObject]
    tags: NotRequired[list[str]]


class LogExperimentResultsInput(TypedDict):
    experimentId: str
    rows: list[ExperimentResultRowDTO]


class LogExperimentResultsResult(TypedDict):
    rowIds: list[str]


class SummarizeExperimentInput(TypedDict):
    experimentId: str
    comparisonExperimentId: NotRequired[str]


class GateExperimentInput(SummarizeExperimentInput):
    thresholds: GateThresholds
    reviewScoreKey: NotRequired[str]


class GateExperimentResult(TypedDict):
    passed: Literal[True]
    summary: ExperimentSummaryDTO


class AddFeedbackInput(TypedDict):
    experimentId: str
    rowId: str
    scores: NotRequired[dict[str, float | None]]
    comment: NotRequired[str]
    source: NotRequired[Literal["app"] | Literal["api"]]


class AddFeedbackResult(TypedDict):
    experimentId: str
    rowId: str
    applied: Literal[True]


class GetReviewProgressInput(TypedDict):
    experimentId: str
    scoreKey: str


class ReviewProgressDTO(TypedDict):
    experimentId: str
    scoreKey: str
    reviewed: float
    total: float
    pending: float
    complete: bool


class AwaitReviewInput(GetReviewProgressInput):
    minimumReviewed: NotRequired[float]
