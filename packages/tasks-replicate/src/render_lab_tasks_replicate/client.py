"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import json
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast
from urllib.parse import urlsplit

import httpx
from render_lab_media_contract import (
    DEFAULT_TRANSFER_MAX_BYTES,
    MediaSource,
    UrlMediaResult,
    assert_media_source,
)
from render_lab_tasks_core.bounded import assert_byte_limit, validate_byte_limit
from render_lab_tasks_core.http import ApiError, HttpClient, enc, nullish

from . import types as t


def convert(value: Any) -> Any:
    if isinstance(value, list):
        return [convert(item) for item in value]
    if isinstance(value, dict):
        if (value.get("kind") == "url" and isinstance(value.get("url"), str)) or (
            value.get("kind") == "dataUri"
            and isinstance(value.get("dataUri"), str)
            and isinstance(value.get("contentType"), str)
            and isinstance(value.get("byteCount"), (int, float))
        ):
            assert_media_source(cast(MediaSource, value))
            return value["url" if value["kind"] == "url" else "dataUri"]
        return {key: convert(item) for key, item in value.items()}
    return value


def media(value: Any) -> list[UrlMediaResult]:
    if isinstance(value, str) and value.startswith("https://"):
        extensions = {
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "gif": "image/gif",
            "webp": "image/webp",
            "svg": "image/svg+xml",
            "mp4": "video/mp4",
            "webm": "video/webm",
            "mov": "video/quicktime",
            "mp3": "audio/mpeg",
            "wav": "audio/wav",
            "ogg": "audio/ogg",
            "flac": "audio/flac",
            "json": "application/json",
            "txt": "text/plain",
        }
        kind = extensions.get(
            urlsplit(value).path.lower().rsplit(".", 1)[-1], "application/octet-stream"
        )
        return [
            {
                "kind": "url",
                "url": value,
                "metadata": {"contentType": kind, "byteCount": None, "truncated": False},
            }
        ]
    if isinstance(value, (dict, list)):
        return [
            item
            for child in (value.values() if isinstance(value, dict) else value)
            for item in media(child)
        ]
    return []


def common(raw: Any) -> dict[str, Any]:
    status = "canceled" if raw.get("status") == "aborted" else raw.get("status")
    if status not in ("starting", "processing", "succeeded", "failed", "canceled"):
        status = "failed"
    error = raw.get("error")
    if error is not None and not isinstance(error, str):
        error = json.dumps(error, ensure_ascii=False, separators=(",", ":"))
    return {
        "status": status,
        "output": raw.get("output"),
        "outputMedia": media(raw.get("output")),
        "error": error or None,
    }


def prediction(raw: Any) -> t.PredictionDTO:
    return cast(
        t.PredictionDTO,
        {
            "predictionId": raw["id"],
            **common(raw),
            "logs": raw.get("logs"),
            "webUrl": (raw.get("urls") or {}).get("web"),
        },
    )


def training(raw: Any) -> t.TrainingDTO:
    return cast(t.TrainingDTO, {"trainingId": raw["id"], **common(raw)})


def file_dto(raw: Any) -> t.FileDTO:
    metadata = raw.get("metadata") or {}
    name = nullish(metadata.get("filename"), metadata.get("name"))
    size = raw.get("size")
    return {
        "fileId": raw["id"],
        "name": name if isinstance(name, str) else None,
        "contentType": raw.get("content_type"),
        "byteCount": size
        if isinstance(size, (int, float)) and not isinstance(size, bool)
        else None,
        "url": raw["urls"]["get"],
        "expiresAt": raw.get("expires_at"),
    }


def finished(kind: str, identifier: str, result: Any) -> None:
    status = result["status"]
    if status == "succeeded":
        return
    if status in ("starting", "processing"):
        raise ValueError(f"{kind} {identifier} is still running.")
    if status == "canceled":
        raise ValueError(f"{kind} {identifier} was canceled.")
    raise ValueError(f"{kind} {identifier} failed: {result['error'] or 'unknown error'}")


class Port(Protocol):
    async def await_prediction(self, input: t.AwaitPredictionInput) -> t.AwaitPredictionResult: ...
    async def await_training(self, input: t.AwaitTrainingInput) -> t.AwaitTrainingResult: ...
    async def cancel_prediction(
        self, input: t.CancelPredictionInput
    ) -> t.CancelPredictionResult: ...
    async def cancel_training(self, input: t.CancelTrainingInput) -> t.CancelTrainingResult: ...
    async def create_prediction(
        self, input: t.CreatePredictionInput
    ) -> t.CreatePredictionResult: ...
    async def create_training(self, input: t.CreateTrainingInput) -> t.CreateTrainingResult: ...
    async def delete_file(self, input: t.DeleteFileInput) -> t.DeleteFileResult: ...
    async def get_file(self, input: t.GetFileInput) -> t.GetFileResult: ...
    async def get_model(self, input: t.GetModelInput) -> t.GetModelResult: ...
    async def get_prediction(self, input: t.GetPredictionInput) -> t.GetPredictionResult: ...
    async def get_training(self, input: t.GetTrainingInput) -> t.GetTrainingResult: ...
    async def upload_file(self, input: t.UploadFileInput) -> t.UploadFileResult: ...


@dataclass(frozen=True)
class Deps:
    replicate: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(
            http, "https://api.replicate.com/v1", auth=self._auth, label="Replicate API"
        )

    def _auth(self) -> dict[str, str]:
        key = self.env.get("REPLICATE_API_TOKEN")
        if not key:
            raise ValueError(
                "REPLICATE_API_TOKEN is not set. Replicate tasks read it lazily "
                "on first use; set it in the environment."
            )
        return {"Authorization": "Bearer " + key}

    async def create_prediction(self, input: t.CreatePredictionInput) -> t.CreatePredictionResult:
        if not input["version"]:
            raise ValueError("Either model or version must be specified")
        body = {"version": input["version"], "input": convert(input["input"])}
        if input.get("webhookUrl"):
            body["webhook"] = input["webhookUrl"]
        if "webhookEvents" in input:
            body["webhook_events_filter"] = input["webhookEvents"]
        if input.get("cancelAfter"):
            body["cancelAfter"] = input["cancelAfter"]
        return {
            "prediction": prediction(await self.api.call("/predictions", method="POST", body=body))
        }

    async def get_prediction(self, input: t.GetPredictionInput) -> t.GetPredictionResult:
        return {
            "prediction": prediction(
                await self.api.call("/predictions/" + enc(input["predictionId"]))
            )
        }

    async def _cancel(self, collection: str, identifier: str) -> Any:
        path = f"/{collection}/{enc(identifier)}"
        try:
            return await self.api.call(path + "/cancel", method="POST")
        except ApiError as error:
            if error.status not in (404, 409):
                raise
            return await self.api.call(path)

    async def cancel_prediction(self, input: t.CancelPredictionInput) -> t.CancelPredictionResult:
        return {"prediction": prediction(await self._cancel("predictions", input["predictionId"]))}

    async def await_prediction(self, input: t.AwaitPredictionInput) -> t.AwaitPredictionResult:
        result = await self.get_prediction(input)
        finished("Prediction", input["predictionId"], result["prediction"])
        return result

    async def create_training(self, input: t.CreateTrainingInput) -> t.CreateTrainingResult:
        body = {"destination": input["destination"], "input": convert(input["input"])}
        if input.get("webhookUrl"):
            body["webhook"] = input["webhookUrl"]
        raw = await self.api.call(
            f"/models/{enc(input['owner'])}/{enc(input['model'])}/versions/{enc(input['versionId'])}/trainings",
            method="POST",
            body=body,
        )
        return {"training": training(raw)}

    async def get_training(self, input: t.GetTrainingInput) -> t.GetTrainingResult:
        return {"training": training(await self.api.call("/trainings/" + enc(input["trainingId"])))}

    async def cancel_training(self, input: t.CancelTrainingInput) -> t.CancelTrainingResult:
        return {"training": training(await self._cancel("trainings", input["trainingId"]))}

    async def await_training(self, input: t.AwaitTrainingInput) -> t.AwaitTrainingResult:
        result = await self.get_training(input)
        finished("Training", input["trainingId"], result["training"])
        return result

    async def upload_file(self, input: t.UploadFileInput) -> t.UploadFileResult:
        source = input["source"]
        assert_media_source(source)
        maximum = validate_byte_limit(
            input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES), DEFAULT_TRANSFER_MAX_BYTES
        )
        if source["kind"] == "dataUri":
            data = base64.b64decode(source["dataUri"].split(",", 1)[1], validate=True)
            content_type = source["contentType"]
            assert_byte_limit("Upload source", data, maximum)
        else:
            async with self.http.stream(
                "GET", source["url"], headers=source.get("headers", {}), follow_redirects=True
            ) as response:
                if not response.is_success:
                    raise ValueError(
                        f"Fetching upload source failed with HTTP {response.status_code}. "
                        f"Provide a reachable HTTPS URL or a bounded data URI."
                    )
                declared = response.headers.get("content-length")
                if declared is not None and declared.isdigit() and int(declared) > maximum:
                    raise ValueError(
                        f"Upload source is {declared} bytes, above the maxBytes "(
                            f"limit of {maximum}. Narrow the source or upload it "
                            f"out of band and pass its URL."
                        )
                    )
                chunks = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(chunks) + len(chunk) > maximum:
                        raise ValueError(
                            f"Upload source exceeds the {maximum}-byte limit. Use "
                            f"a smaller source or pass its URL."
                        )
                    chunks.extend(chunk)
                data = bytes(chunks)
                content_type = response.headers.get("content-type", "application/octet-stream")
        metadata = {"filename": input["name"]} if input.get("name") else {}
        response = await self.http.post(
            "https://api.replicate.com/v1/files",
            headers=self._auth(),
            files={
                "content": ("blob_0", data, content_type),
                "metadata": (
                    "blob",
                    json.dumps(metadata, separators=(",", ":")).encode(),
                    "application/json",
                ),
            },
        )
        if not response.is_success:
            raise ApiError(response.status_code, "Replicate file upload failed")
        return {"file": file_dto(response.json())}

    async def get_file(self, input: t.GetFileInput) -> t.GetFileResult:
        return {"file": file_dto(await self.api.call("/files/" + enc(input["fileId"])))}

    async def delete_file(self, input: t.DeleteFileInput) -> t.DeleteFileResult:
        try:
            await self.api.call("/files/" + enc(input["fileId"]), method="DELETE")
        except ApiError as error:
            if error.status not in (404, 409):
                raise
        return {"fileId": input["fileId"], "deleted": True}

    async def get_model(self, input: t.GetModelInput) -> t.GetModelResult:
        raw = await self.api.call(f"/models/{enc(input['owner'])}/{enc(input['name'])}")
        return {
            "model": {
                "owner": raw["owner"],
                "name": raw["name"],
                "description": raw.get("description"),
                "visibility": raw.get("visibility"),
                "latestVersionId": (raw.get("latest_version") or {}).get("id"),
            }
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(replicate=Client(http))


ReplicatePort = Port
ReplicateClient = Client
ReplicateDeps = Deps
