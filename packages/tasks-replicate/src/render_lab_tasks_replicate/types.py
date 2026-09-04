"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from render_lab_media_contract import MediaSource, UrlMediaResult

type ReplicateStatus = (
    Literal["starting"]
    | Literal["processing"]
    | Literal["succeeded"]
    | Literal["failed"]
    | Literal["canceled"]
)

type JsonValue = None | bool | float | str | list[JsonValue] | dict[str, JsonValue]


class PredictionDTO(TypedDict):
    predictionId: str
    status: ReplicateStatus
    output: JsonValue | None
    outputMedia: list[UrlMediaResult]
    error: str | None
    logs: str | None
    webUrl: str | None


class TrainingDTO(TypedDict):
    trainingId: str
    status: ReplicateStatus
    output: JsonValue | None
    outputMedia: list[UrlMediaResult]
    error: str | None


class FileDTO(TypedDict):
    fileId: str
    name: str | None
    contentType: str | None
    byteCount: float | None
    url: str
    expiresAt: str | None


class ModelDTO(TypedDict):
    owner: str
    name: str
    description: str | None
    visibility: str | None
    latestVersionId: str | None


class CreatePredictionInput(TypedDict):
    version: str
    input: dict[str, JsonValue | MediaSource]
    webhookUrl: NotRequired[str]
    webhookEvents: NotRequired[
        list[Literal["start"] | Literal["output"] | Literal["logs"] | Literal["completed"]]
    ]
    cancelAfter: NotRequired[str]


class CreatePredictionResult(TypedDict):
    prediction: PredictionDTO


class GetPredictionInput(TypedDict):
    predictionId: str


class GetPredictionResult(TypedDict):
    prediction: PredictionDTO


class AwaitPredictionInput(TypedDict):
    predictionId: str


class AwaitPredictionResult(TypedDict):
    prediction: PredictionDTO


class CancelPredictionInput(TypedDict):
    predictionId: str


class CancelPredictionResult(TypedDict):
    prediction: PredictionDTO


class CreateTrainingInput(TypedDict):
    owner: str
    model: str
    versionId: str
    destination: str
    input: dict[str, JsonValue | MediaSource]
    webhookUrl: NotRequired[str]


class CreateTrainingResult(TypedDict):
    training: TrainingDTO


class GetTrainingInput(TypedDict):
    trainingId: str


class GetTrainingResult(TypedDict):
    training: TrainingDTO


class AwaitTrainingInput(TypedDict):
    trainingId: str


class AwaitTrainingResult(TypedDict):
    training: TrainingDTO


class CancelTrainingInput(TypedDict):
    trainingId: str


class CancelTrainingResult(TypedDict):
    training: TrainingDTO


class UploadFileInput(TypedDict):
    source: MediaSource
    name: NotRequired[str]
    maxSourceBytes: NotRequired[float]


class UploadFileResult(TypedDict):
    file: FileDTO


class GetFileInput(TypedDict):
    fileId: str


class GetFileResult(TypedDict):
    file: FileDTO


class DeleteFileInput(TypedDict):
    fileId: str


class DeleteFileResult(TypedDict):
    fileId: str
    deleted: Literal[True]


class GetModelInput(TypedDict):
    owner: str
    name: str


class GetModelResult(TypedDict):
    model: ModelDTO
