"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_media_contract import (
    DEFAULT_TRANSFER_MAX_BYTES,
    MAX_INLINE_MEDIA_BYTES,
    MediaMetadata,
    MediaResult,
    MediaSource,
    assert_media_destination,
    assert_media_source,
)
from render_lab_tasks_core.bounded import validate_byte_limit
from render_lab_tasks_core.http import ApiError, HttpClient, enc, nullish, query

from . import types as t


def positive_limit(value: float) -> int:
    if isinstance(value, bool) or not math.isfinite(value) or value < 1 or int(value) != value:
        raise ValueError("Media byte limits must be positive integers.")
    return int(value)


def content_type(format: str | None) -> str:
    if format and format.startswith("pcm"):
        return "audio/pcm"
    if format and format.startswith(("ulaw", "alaw")):
        return "audio/basic"
    if format and format.startswith("opus"):
        return "audio/opus"
    return "audio/mpeg"


class Port(Protocol):
    async def await_dubbing(self, input: t.AwaitDubbingInput) -> t.AwaitDubbingResult: ...
    async def clone_voice(self, input: t.CloneVoiceInput) -> t.CloneVoiceResult: ...
    async def create_dubbing(self, input: t.CreateDubbingInput) -> t.CreateDubbingResult: ...
    async def create_sound_effect(
        self, input: t.CreateSoundEffectInput
    ) -> t.CreateSoundEffectResult: ...
    async def create_speech(self, input: t.CreateSpeechInput) -> t.CreateSpeechResult: ...
    async def delete_dubbing(self, input: t.DeleteDubbingInput) -> t.DeleteDubbingResult: ...
    async def delete_voice(self, input: t.DeleteVoiceInput) -> t.DeleteVoiceResult: ...
    async def export_dubbing(self, input: t.ExportDubbingInput) -> t.ExportDubbingResult: ...
    async def get_dubbing(self, input: t.GetDubbingInput) -> t.GetDubbingResult: ...
    async def isolate_audio(self, input: t.IsolateAudioInput) -> t.IsolateAudioResult: ...
    async def list_voices(self, input: t.ListVoicesInput) -> t.ListVoicesResult: ...
    async def transform_voice(self, input: t.TransformVoiceInput) -> t.TransformVoiceResult: ...


@dataclass(frozen=True)
class Deps:
    elevenlabs: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(
            http, "https://api.elevenlabs.io/v1", auth=self._auth, label="ElevenLabs API"
        )

    def _auth(self) -> dict[str, str]:
        key = self.env.get("ELEVENLABS_API_KEY")
        if not key:
            raise ValueError(
                "ELEVENLABS_API_KEY is not set. ElevenLabs tasks read it lazily "
                "on first use; set it in the environment."
            )
        return {"xi-api-key": key}

    async def _source(self, source: MediaSource, maximum: float) -> tuple[bytes, str]:
        assert_media_source(source)
        cap = positive_limit(maximum)
        if source["kind"] == "dataUri":
            data = base64.b64decode(source["dataUri"].split(",", 1)[1], validate=True)
            if len(data) > cap:
                raise ValueError(
                    f"Media source is {len(data)} bytes, above the maxSourceBytes limit of {cap}."
                )
            return data, source["contentType"]
        async with self.http.stream(
            "GET", source["url"], headers=source.get("headers", {}), follow_redirects=True
        ) as response:
            if not response.is_success:
                raise ValueError(
                    f"Fetching media source failed with status {response.status_code}."
                )
            buffer = bytearray()
            async for chunk in response.aiter_bytes():
                size = len(buffer) + len(chunk)
                if size > cap:
                    raise ValueError(
                        f"Media source is at least {size} bytes, above the "
                        f"maxSourceBytes limit of {cap}."
                    )
                buffer.extend(chunk)
            return bytes(buffer), response.headers.get("content-type", "application/octet-stream")

    async def _multipart(
        self, path: str, fields: dict[str, Any], files: list[tuple[str, Any]]
    ) -> Any:
        parts = [(key, (None, str(value))) for key, value in fields.items()] + files
        response = await self.http.post(
            "https://api.elevenlabs.io/v1" + path, files=parts, headers=self._auth()
        )
        if not response.is_success:
            raise ApiError(response.status_code, "ElevenLabs request failed")
        return response.json()

    async def _audio(
        self,
        path: str,
        delivery: t.MediaDelivery,
        content_type: str,
        *,
        method: str = "POST",
        body: Any = None,
        files: list[tuple[str, Any]] | None = None,
    ) -> MediaResult:
        destination = delivery.get("destination")
        if destination is not None:
            assert_media_destination(destination)
            cap = int(destination["maxBytes"])
        else:
            cap = validate_byte_limit(
                min(delivery.get("maxInlineBytes", MAX_INLINE_MEDIA_BYTES), MAX_INLINE_MEDIA_BYTES),
                MAX_INLINE_MEDIA_BYTES,
            )
        options: dict[str, Any] = {"headers": self._auth()}
        if files is not None:
            options["files"] = files
        elif body is not None:
            options["json"] = body
        async with self.http.stream(
            method, "https://api.elevenlabs.io/v1" + path, **options
        ) as response:
            if not response.is_success:
                raise ApiError(response.status_code, "ElevenLabs audio request failed")
            data = bytearray()
            async for chunk in response.aiter_bytes():
                size = len(data) + len(chunk)
                if size > cap:
                    if destination is not None:
                        raise ValueError(
                            f"Generated media is at least {size} bytes, above the "
                            f"destination maxBytes of {cap}."
                        )
                    raise ValueError(
                        f"Generated media exceeds the {cap}-byte inline limit. "
                        f"Provide a signed PUT destination for large media."
                    )
                data.extend(chunk)
        metadata: MediaMetadata = {
            "contentType": content_type,
            "byteCount": len(data),
            "truncated": False,
        }
        if destination is not None:
            try:
                uploaded = await self.http.put(
                    destination["url"],
                    content=bytes(data),
                    headers={"content-type": content_type, **destination.get("headers", {})},
                )
            except httpx.HTTPError:
                raise ValueError("Uploading media to the signed destination failed.") from None
            if not uploaded.is_success:
                raise ValueError(
                    f"Uploading media to the signed destination failed with status "
                    f"{uploaded.status_code}."
                )
            return {"kind": "uploaded", "reference": destination["reference"], "metadata": metadata}
        return {"kind": "base64", "base64": base64.b64encode(data).decode(), "metadata": metadata}

    async def list_voices(self, input: t.ListVoicesInput) -> t.ListVoicesResult:
        path = "/voices"
        raw = await self.api.call(path)
        return {
            "voices": [
                {
                    "voiceId": voice["voice_id"],
                    "name": voice.get("name") or "",
                    "category": voice.get("category"),
                    "description": voice.get("description"),
                }
                for voice in raw["voices"]
            ]
        }

    async def clone_voice(self, input: t.CloneVoiceInput) -> t.CloneVoiceResult:
        if not input["samples"]:
            raise ValueError("cloneVoice requires at least one audio sample.")
        files = []
        for source in input["samples"]:
            data, kind = await self._source(
                source, input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES)
            )
            files.append(("files", ("blob", data, kind)))
        fields = {"name": input["name"]}
        if input.get("description"):
            fields["description"] = input["description"]
        raw = await self._multipart("/voices/add", fields, files)
        return {
            "voice": {
                "voiceId": raw["voice_id"],
                "name": input["name"],
                "category": None,
                "description": input.get("description"),
            }
        }

    async def delete_voice(self, input: t.DeleteVoiceInput) -> t.DeleteVoiceResult:
        await self._delete("/voices/" + enc(input["voiceId"]))
        return {"voiceId": input["voiceId"], "deleted": True}

    async def _delete(self, path: str) -> None:
        try:
            await self.api.call(path, method="DELETE")
        except ApiError as error:
            if error.status != 404:
                raise

    async def create_speech(self, input: t.CreateSpeechInput) -> t.CreateSpeechResult:
        path = "/text-to-speech/" + enc(input["voiceId"])
        if input.get("outputFormat"):
            path += "?" + query({"output_format": input["outputFormat"]})
        body = {"text": input["text"]}
        if input.get("modelId"):
            body["model_id"] = input["modelId"]
        return {
            "media": await self._audio(
                path, input, content_type(input.get("outputFormat")), body=body
            )
        }

    async def transform_voice(self, input: t.TransformVoiceInput) -> t.TransformVoiceResult:
        data, kind = await self._source(
            input["source"], input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES)
        )
        path = "/speech-to-speech/" + enc(input["voiceId"])
        if input.get("outputFormat"):
            path += "?" + query({"output_format": input["outputFormat"]})
        files: list[tuple[str, Any]] = [("audio", ("blob", data, kind))]
        if input.get("modelId"):
            files.append(("model_id", (None, input["modelId"])))
        return {
            "media": await self._audio(
                path, input, content_type(input.get("outputFormat")), files=files
            )
        }

    async def create_sound_effect(
        self, input: t.CreateSoundEffectInput
    ) -> t.CreateSoundEffectResult:
        body: dict[str, Any] = {"text": input["text"]}
        for key, value in (
            ("durationSeconds", "duration_seconds"),
            ("promptInfluence", "prompt_influence"),
        ):
            if key in input:
                body[value] = input.get(key)
        return {"media": await self._audio("/sound-generation", input, "audio/mpeg", body=body)}

    async def isolate_audio(self, input: t.IsolateAudioInput) -> t.IsolateAudioResult:
        data, kind = await self._source(
            input["source"], input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES)
        )
        return {
            "media": await self._audio(
                "/audio-isolation", input, "audio/mpeg", files=[("audio", ("blob", data, kind))]
            )
        }

    async def create_dubbing(self, input: t.CreateDubbingInput) -> t.CreateDubbingResult:
        fields = {"target_lang": input["targetLanguage"]}
        for key, value in (("name", "name"), ("sourceLanguage", "source_lang")):
            if input.get(key):
                fields[value] = cast(str, input.get(key))
        files: list[tuple[str, Any]] = []
        source = input["source"]
        if source["kind"] == "url":
            assert_media_source(source)
            fields["source_url"] = source["url"]
        else:
            data, kind = await self._source(
                source, input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES)
            )
            files.append(("file", ("blob", data, kind)))
        raw = await self._multipart("/dubbing", fields, files)
        return {"dubbingId": raw["dubbing_id"], "status": "queued"}

    async def get_dubbing(self, input: t.GetDubbingInput) -> t.GetDubbingResult:
        raw = await self.api.call("/dubbing/" + enc(input["dubbingId"]))
        status = (
            raw["status"]
            if raw["status"] in ("dubbed", "failed", "dubbing", "queued")
            else "queued"
        )
        return {
            "dubbing": {
                "dubbingId": raw["dubbing_id"],
                "name": raw.get("name"),
                "status": cast(t.DubbingStatus, status),
                "targetLanguages": raw.get("target_languages") or [],
                "error": raw.get("error"),
            }
        }

    async def await_dubbing(self, input: t.AwaitDubbingInput) -> t.AwaitDubbingResult:
        result = await self.get_dubbing(input)
        dubbing = result["dubbing"]
        if dubbing["status"] == "dubbed":
            return result
        if dubbing["status"] == "failed":
            raise ValueError(
                f"Dubbing {input['dubbingId']} failed: {nullish(dubbing['error'], 'unknown error')}"
            )
        raise ValueError(f"Dubbing {input['dubbingId']} is still {dubbing['status']}.")

    async def export_dubbing(self, input: t.ExportDubbingInput) -> t.ExportDubbingResult:
        return {
            "media": await self._audio(
                f"/dubbing/{enc(input['dubbingId'])}/audio/{enc(input['targetLanguage'])}",
                input,
                "audio/mpeg",
                method="GET",
            )
        }

    async def delete_dubbing(self, input: t.DeleteDubbingInput) -> t.DeleteDubbingResult:
        await self._delete("/dubbing/" + enc(input["dubbingId"]))
        return {"dubbingId": input["dubbingId"], "deleted": True}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(elevenlabs=Client(http))


ElevenlabsPort = Port
ElevenlabsClient = Client
ElevenlabsDeps = Deps
