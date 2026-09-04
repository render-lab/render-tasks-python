"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from render_lab_media_contract import MediaDestination, MediaResult, MediaSource


class VoiceDTO(TypedDict):
    voiceId: str
    name: str
    category: str | None
    description: str | None


type DubbingStatus = Literal["queued"] | Literal["dubbing"] | Literal["dubbed"] | Literal["failed"]


class DubbingDTO(TypedDict):
    dubbingId: str
    name: str | None
    status: DubbingStatus
    targetLanguages: list[str]
    error: str | None


class MediaDelivery(TypedDict):
    destination: NotRequired[MediaDestination]
    maxInlineBytes: NotRequired[float]


class ListVoicesInput(TypedDict):
    search: NotRequired[str]


class ListVoicesResult(TypedDict):
    voices: list[VoiceDTO]


class CloneVoiceInput(TypedDict):
    name: str
    samples: list[MediaSource]
    description: NotRequired[str]
    maxSourceBytes: NotRequired[float]


class CloneVoiceResult(TypedDict):
    voice: VoiceDTO


class DeleteVoiceInput(TypedDict):
    voiceId: str


class DeleteVoiceResult(TypedDict):
    voiceId: str
    deleted: Literal[True]


class CreateSpeechInput(MediaDelivery):
    text: str
    voiceId: str
    modelId: NotRequired[str]
    outputFormat: NotRequired[str]


class CreateSpeechResult(TypedDict):
    media: MediaResult


class TransformVoiceInput(MediaDelivery):
    source: MediaSource
    voiceId: str
    modelId: NotRequired[str]
    outputFormat: NotRequired[str]
    maxSourceBytes: NotRequired[float]


class TransformVoiceResult(TypedDict):
    media: MediaResult


class CreateSoundEffectInput(MediaDelivery):
    text: str
    durationSeconds: NotRequired[float]
    promptInfluence: NotRequired[float]


class CreateSoundEffectResult(TypedDict):
    media: MediaResult


class IsolateAudioInput(MediaDelivery):
    source: MediaSource
    maxSourceBytes: NotRequired[float]


class IsolateAudioResult(TypedDict):
    media: MediaResult


class CreateDubbingInput(TypedDict):
    source: MediaSource
    targetLanguage: str
    sourceLanguage: NotRequired[str]
    name: NotRequired[str]
    maxSourceBytes: NotRequired[float]


class CreateDubbingResult(TypedDict):
    dubbingId: str
    status: DubbingStatus


class GetDubbingInput(TypedDict):
    dubbingId: str


class GetDubbingResult(TypedDict):
    dubbing: DubbingDTO


class AwaitDubbingInput(TypedDict):
    dubbingId: str


class AwaitDubbingResult(TypedDict):
    dubbing: DubbingDTO


class ExportDubbingInput(MediaDelivery):
    dubbingId: str
    targetLanguage: str


class ExportDubbingResult(TypedDict):
    media: MediaResult


class DeleteDubbingInput(TypedDict):
    dubbingId: str


class DeleteDubbingResult(TypedDict):
    dubbingId: str
    deleted: Literal[True]
