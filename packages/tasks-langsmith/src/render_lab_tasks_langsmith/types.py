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
    name: str
    description: str | None
    createdAt: str


class EnsureDatasetInput(TypedDict):
    name: str
    description: NotRequired[str]


class ExampleDTO(TypedDict):
    id: str
    datasetId: str
    inputs: JsonObject
    outputs: NotRequired[JsonObject]
    metadata: NotRequired[JsonObject]
    createdAt: str


class UpsertExampleDTO(TypedDict):
    id: str
    inputs: JsonObject
    outputs: NotRequired[JsonObject]
    metadata: NotRequired[JsonObject]


class UpsertExamplesInput(TypedDict):
    datasetId: str
    examples: list[UpsertExampleDTO]


class UpsertExamplesResult(TypedDict):
    exampleIds: list[str]


class ListExamplesInput(TypedDict):
    datasetId: str
    limit: NotRequired[float]
    offset: NotRequired[float]
    metadata: NotRequired[JsonObject]


class ListExamplesResult(TypedDict):
    examples: list[ExampleDTO]
    nextOffset: float | None


class ExperimentDTO(TypedDict):
    id: str
    name: str
    referenceDatasetId: str
    description: str | None
    startTime: str
    endTime: str | None


class EnsureExperimentInput(TypedDict):
    name: str
    referenceDatasetId: str
    description: NotRequired[str]
    metadata: NotRequired[JsonObject]


type RunType = (
    Literal["chain"]
    | Literal["llm"]
    | Literal["tool"]
    | Literal["retriever"]
    | Literal["embedding"]
    | Literal["prompt"]
    | Literal["parser"]
)


class ExperimentRunDTO(TypedDict):
    id: str
    traceId: str
    name: str
    runType: RunType
    inputs: JsonObject
    outputs: NotRequired[JsonObject]
    error: NotRequired[str]
    startTime: str
    endTime: str
    referenceExampleId: NotRequired[str]
    metadata: NotRequired[JsonObject]


class LogExperimentRunsInput(TypedDict):
    experimentId: str
    runs: list[ExperimentRunDTO]


class LogExperimentRunsResult(TypedDict):
    runIds: list[str]


class CloseExperimentInput(TypedDict):
    experimentId: str
    endTime: NotRequired[str]


class CloseExperimentResult(TypedDict):
    experimentId: str
    endTime: str
    closed: Literal[True]


class FeedbackStatsDTO(TypedDict):
    key: str
    count: float
    mean: float | None


class ExperimentStatsDTO(TypedDict):
    experimentId: str
    runCount: float
    errorRate: float
    latencyP50: float | None
    latencyP99: float | None
    totalTokens: float | None
    totalCost: float | None
    feedback: dict[str, FeedbackStatsDTO]


class GetExperimentStatsInput(TypedDict):
    experimentId: str


class GateExperimentInput(TypedDict):
    experimentId: str
    thresholds: GateThresholds


class GateExperimentResult(TypedDict):
    passed: Literal[True]
    stats: ExperimentStatsDTO


class AddFeedbackInput(TypedDict):
    feedbackId: str
    runId: str
    key: str
    score: NotRequired[float]
    value: NotRequired[JsonValue]
    comment: NotRequired[str]


class AddFeedbackResult(TypedDict):
    feedbackId: str
    runId: str
    applied: Literal[True]


class CreateComparisonInput(TypedDict):
    comparisonId: str
    name: str
    experimentIds: list[str]
    referenceDatasetId: str
    description: NotRequired[str]
    metadata: NotRequired[JsonObject]


class ComparisonDTO(TypedDict):
    id: str
    name: str
    experimentIds: list[str]
    referenceDatasetId: str
    createdAt: str


class StartReviewInput(TypedDict):
    queueName: str
    runIds: list[str]
    feedbackKeys: list[str]
    description: NotRequired[str]
    rubricInstructions: NotRequired[str]


class StartReviewResult(TypedDict):
    queueId: str
    runIds: list[str]
    feedbackKeys: list[str]


class AwaitReviewInput(TypedDict):
    queueId: str
    runIds: list[str]
    feedbackKeys: list[str]


class ReviewProgressDTO(TypedDict):
    queueId: str
    reviewedRunIds: list[str]
    pendingRunIds: list[str]
    complete: bool
