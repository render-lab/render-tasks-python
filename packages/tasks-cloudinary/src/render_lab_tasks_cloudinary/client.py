"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import hashlib
import math
import os
import time
import uuid
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_media_contract import DEFAULT_TRANSFER_MAX_BYTES, assert_media_source
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    pick,
    query,
)

from . import types as t


def positive_limit(value: float) -> int:
    if isinstance(value, bool) or not math.isfinite(value) or value < 1 or int(value) != value:
        raise ValueError("Media byte limits must be positive integers.")
    return int(value)


def encode_value(value: Any) -> str:
    if isinstance(value, dict):
        return "|".join(
            str(k).replace("=", "\\=").replace("|", "\\|")
            + "="
            + js_string(v).replace("=", "\\=").replace("|", "\\|")
            for k, v in value.items()
        )
    if isinstance(value, list):
        return ",".join(map(js_string, value))
    return js_string(value)


def asset(value: Any) -> t.CloudinaryAssetDTO:
    raw = value or {}
    resource = raw.get("resource_type") if raw.get("resource_type") in ("video", "raw") else "image"
    format = raw.get("format") if isinstance(raw.get("format"), str) else None
    context = raw.get("context") or {}
    if isinstance(context, dict):
        context = context.get("custom", context)
    context = (
        {
            k: js_string(v)
            for k, v in context.items()
            if v is not None and not isinstance(v, (dict, list))
        }
        if isinstance(context, dict)
        else {}
    )

    def string(key: str) -> str:
        return raw[key] if isinstance(raw.get(key), str) else ""

    def number(key: str) -> float | None:
        value = raw.get(key)
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    return {
        "assetId": string("asset_id"),
        "publicId": string("public_id"),
        "version": number("version") or 0,
        "resourceType": cast(t.CloudinaryResourceType, resource),
        "deliveryType": cast(t.CloudinaryDeliveryType, raw.get("type"))
        if raw.get("type") in ("private", "authenticated")
        else "upload",
        "format": format,
        "contentType": f"{resource}/{format}" if format and resource != "raw" else None,
        "byteCount": number("bytes") or 0,
        "width": number("width"),
        "height": number("height"),
        "secureUrl": string("secure_url"),
        "tags": [x for x in raw.get("tags", []) if isinstance(x, str)],
        "context": context,
        "createdAt": string("created_at"),
    }


class Port(Protocol):
    async def add_tags(self, input: t.AddTagsInput) -> t.TagAssetsResult: ...
    async def delete_asset(self, input: t.DeleteAssetInput) -> t.DeleteAssetResult: ...
    async def generate_derivatives(
        self, input: t.GenerateDerivativesInput
    ) -> t.GenerateDerivativesResult: ...
    async def get_asset(self, input: t.GetAssetInput) -> t.AssetResult: ...
    async def remove_tags(self, input: t.RemoveTagsInput) -> t.TagAssetsResult: ...
    async def rename_asset(self, input: t.RenameAssetInput) -> t.RenameAssetResult: ...
    async def replace_asset(self, input: t.ReplaceAssetInput) -> t.AssetResult: ...
    async def restore_assets(self, input: t.RestoreAssetsInput) -> t.RestoreAssetsResult: ...
    async def search_assets(self, input: t.SearchAssetsInput) -> t.SearchAssetsResult: ...
    async def update_asset(self, input: t.UpdateAssetInput) -> t.AssetResult: ...
    async def upload_asset(self, input: t.UploadAssetInput) -> t.AssetResult: ...
    async def upload_large_asset(self, input: t.UploadLargeAssetInput) -> t.AssetResult: ...


@dataclass(frozen=True)
class Deps:
    cloudinary: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.now: Callable[[], int] = lambda: int(time.time())
        self.api = HttpClient(http, self._base, auth=self._auth, label="Cloudinary API")

    def _credentials(self) -> tuple[str, str, str]:
        values = tuple(
            self.env.get(key, "")
            for key in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET")
        )
        if not all(values):
            raise ValueError(
                "CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET "
                "are required for the cloudinary.* tasks."
            )
        return cast(tuple[str, str, str], values)

    def _base(self) -> str:
        return "https://api.cloudinary.com/v1_1/" + enc(self._credentials()[0])

    def _auth(self) -> dict[str, str]:
        _, key, secret = self._credentials()
        return {"Authorization": "Basic " + base64.b64encode(f"{key}:{secret}".encode()).decode()}

    async def _get(self, input: t.CloudinaryAssetRef) -> t.CloudinaryAssetDTO:
        return asset(
            await self.api.call(
                f"/resources/{input.get('resourceType', 'image')}/"
                f"{input.get('deliveryType', 'upload')}/{enc(input['publicId'])}",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        )

    async def _find(self, input: t.CloudinaryAssetRef) -> t.CloudinaryAssetDTO | None:
        try:
            return await self._get(input)
        except ApiError as error:
            if error.status != 404:
                raise
            return None

    async def _upload_api(
        self,
        action: str,
        resource: str,
        params: dict[str, Any],
        *,
        file: tuple[str, bytes, str] | str | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        _, key, secret = self._credentials()
        if action in ("upload", "explicit"):
            params = {k: int(v) if isinstance(v, bool) else v for k, v in params.items()}
        values = {
            k: encode_value(v)
            for k, v in {**params, "timestamp": self.now()}.items()
            if v is not None
        }
        values = {k: v for k, v in values.items() if v != ""}
        signature = hashlib.sha1(
            ("&".join(k + "=" + values[k] for k in sorted(values)) + secret).encode()
        ).hexdigest()
        values.update(api_key=key, signature=signature)
        files: list[tuple[str, Any]] = []
        for k, v in values.items():
            if k == "public_ids":
                files.extend(("public_ids[]", (None, item)) for item in params[k])
            else:
                files.append((k, (None, v)))
        if file is not None:
            files.append(("file", (None, file) if isinstance(file, str) else file))
        response = await self.http.post(
            self._base() + f"/{resource}/{action}", files=files, headers=headers
        )
        if not response.is_success:
            raise ApiError(response.status_code, "Cloudinary request failed.")
        return response.json()

    async def _write(
        self, input: t.UploadAssetInput, *, overwrite: bool, large: bool = False
    ) -> t.CloudinaryAssetDTO:
        self._credentials()
        source = input["source"]
        assert_media_source(source)
        maximum = positive_limit(input.get("maxSourceBytes", DEFAULT_TRANSFER_MAX_BYTES))
        params = {
            "public_id": input["publicId"],
            "type": input.get("deliveryType", "upload"),
            "overwrite": overwrite,
            **pick(input, "folder", "tags", "context", "invalidate"),
        }
        resource = input.get("resourceType", "image")
        if source["kind"] == "dataUri":
            return asset(await self._upload_api("upload", resource, params, file=source["dataUri"]))
        chunk_size = (
            positive_limit(cast(Any, input).get("chunkSizeBytes", 20000000)) if large else maximum
        )
        upload_id = uuid.uuid4().hex
        buffer = bytearray()
        total = sent = 0
        raw: Any = None
        async with self.http.stream(
            "GET", source["url"], headers=source.get("headers", {}), follow_redirects=True
        ) as response:
            if not response.is_success:
                raise ValueError(
                    f"Cloudinary source fetch failed with status {response.status_code}."
                )
            content_type = response.headers.get("content-type", "application/octet-stream")
            async for data in response.aiter_bytes():
                total += len(data)
                if total > maximum:
                    raise ValueError(
                        f"Cloudinary source exceeds {maximum} bytes; raise "
                        f"maxSourceBytes or upload a smaller asset."
                    )
                buffer.extend(data)
                while large and len(buffer) > chunk_size:
                    chunk = bytes(buffer[:chunk_size])
                    del buffer[:chunk_size]
                    raw = await self._upload_api(
                        "upload",
                        resource,
                        params,
                        file=("file", chunk, content_type),
                        headers={
                            "X-Unique-Upload-Id": upload_id,
                            "Content-Range": f"bytes {sent}-{sent + len(chunk) - 1}/*",
                        },
                    )
                    sent += len(chunk)
            headers = (
                {
                    "X-Unique-Upload-Id": upload_id,
                    "Content-Range": f"bytes {sent}-{total - 1}/{total}",
                }
                if large
                else None
            )
            raw = await self._upload_api(
                "upload",
                resource,
                params,
                file=("file", bytes(buffer), content_type),
                headers=headers,
            )
        return asset(raw)

    async def _ensure(
        self, input: t.UploadAssetInput, operation: str, large: bool
    ) -> t.AssetResult:
        if not input["publicId"]:
            raise ValueError(f"cloudinary.{operation} requires a non-empty publicId.")
        existing = await self._find(input)
        if existing is not None:
            return {"asset": existing}
        try:
            return {"asset": await self._write(input, overwrite=False, large=large)}
        except Exception:
            winner = await self._find(input)
            if winner is not None:
                return {"asset": winner}
            raise

    async def upload_asset(self, input: t.UploadAssetInput) -> t.AssetResult:
        return await self._ensure(input, "uploadAsset", False)

    async def upload_large_asset(self, input: t.UploadLargeAssetInput) -> t.AssetResult:
        return await self._ensure(input, "uploadLargeAsset", True)

    async def replace_asset(self, input: t.ReplaceAssetInput) -> t.AssetResult:
        if not input["publicId"]:
            raise ValueError("cloudinary.replaceAsset requires a non-empty publicId.")
        return {"asset": await self._write(input, overwrite=True)}

    async def get_asset(self, input: t.GetAssetInput) -> t.AssetResult:
        return {"asset": await self._get(input)}

    async def search_assets(self, input: t.SearchAssetsInput) -> t.SearchAssetsResult:
        body: dict[str, Any] = {"expression": input["expression"]}
        if "maxResults" in input:
            body["max_results"] = input["maxResults"]
        if "nextCursor" in input:
            body["next_cursor"] = input["nextCursor"]
        raw = await self.api.call("/resources/search", method="POST", body=body)
        resources = raw.get("resources", [])
        return {
            "assets": [asset(row) for row in resources],
            "nextCursor": raw.get("next_cursor"),
            "totalCount": raw.get("total_count", len(resources)),
        }

    async def update_asset(self, input: t.UpdateAssetInput) -> t.AssetResult:
        params = pick(input, "tags", "context")
        if input.get("moderationStatus"):
            params["moderation_status"] = input["moderationStatus"]
        raw = await self.api.call(
            f"/resources/{input.get('resourceType', 'image')}/"
            f"{input.get('deliveryType', 'upload')}/{enc(input['publicId'])}",
            method="POST",
            raw_body=query({k: encode_value(v) for k, v in params.items()}),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        return {"asset": asset(raw)}

    async def rename_asset(self, input: t.RenameAssetInput) -> t.RenameAssetResult:
        try:
            raw = await self._upload_api(
                "rename",
                input.get("resourceType", "image"),
                {
                    "from_public_id": input["publicId"],
                    "to_public_id": input["toPublicId"],
                    "type": input.get("deliveryType", "upload"),
                    "overwrite": False,
                    **pick(input, "invalidate"),
                },
            )
            return {"asset": asset(raw)}
        except ApiError as error:
            if error.status != 404:
                raise
            return {
                "asset": await self._get(
                    cast(t.CloudinaryAssetRef, {**input, "publicId": input["toPublicId"]})
                )
            }

    async def delete_asset(self, input: t.DeleteAssetInput) -> t.DeleteAssetResult:
        try:
            await self._upload_api(
                "destroy",
                input.get("resourceType", "image"),
                {
                    "public_id": input["publicId"],
                    "type": input.get("deliveryType", "upload"),
                    **pick(input, "invalidate"),
                },
            )
        except ApiError as error:
            if error.status != 404:
                raise
        return {"publicId": input["publicId"], "deleted": True}

    async def restore_assets(self, input: t.RestoreAssetsInput) -> t.RestoreAssetsResult:
        if not input["assetIds"]:
            raise ValueError("cloudinary.restoreAssets requires a non-empty assetIds list.")
        raw = await self.api.call(
            "/resources/image/upload/restore",
            method="POST",
            body={"public_ids": input["assetIds"]},
        )
        return {
            "assets": [
                asset(value)
                for value in raw.values()
                if isinstance(value, dict) and isinstance(value.get("public_id"), str)
            ]
        }

    async def generate_derivatives(
        self, input: t.GenerateDerivativesInput
    ) -> t.GenerateDerivativesResult:
        if not input["transformations"]:
            raise ValueError(
                "cloudinary.generateDerivatives requires a non-empty transformations list."
            )
        if not input["notificationUrl"]:
            raise ValueError(
                "cloudinary.generateDerivatives requires a notificationUrl for async completion."
            )
        raw = await self._upload_api(
            "explicit",
            input.get("resourceType", "image"),
            {
                "public_id": input["publicId"],
                "type": input.get("deliveryType", "upload"),
                "eager": "|".join(input["transformations"]),
                "eager_async": True,
                "eager_notification_url": input["notificationUrl"],
            },
        )
        eager = raw.get("eager", [])
        return {
            "publicId": input["publicId"],
            "accepted": True,
            "transformations": [
                {
                    "transformation": value,
                    "secureUrl": eager[i].get("secure_url") if i < len(eager) else None,
                }
                for i, value in enumerate(input["transformations"])
            ],
        }

    async def _tags(self, input: t.AddTagsInput, remove: bool) -> t.TagAssetsResult:
        operation = "removeTags" if remove else "addTags"
        for field in ("publicIds", "tags"):
            if not input[field]:
                raise ValueError(f"cloudinary.{operation} requires a non-empty {field} list.")
        for tag in input["tags"]:
            await self._upload_api(
                "tags",
                "image",
                {
                    "tag": tag,
                    "public_ids": input["publicIds"],
                    "command": "remove" if remove else "add",
                },
            )
        return {"publicIds": input["publicIds"], "tags": input["tags"]}

    async def add_tags(self, input: t.AddTagsInput) -> t.TagAssetsResult:
        return await self._tags(input, False)

    async def remove_tags(self, input: t.RemoveTagsInput) -> t.TagAssetsResult:
        return await self._tags(input, True)


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(cloudinary=Client(http))


CloudinaryPort = Port
CloudinaryClient = Client
CloudinaryDeps = Deps
