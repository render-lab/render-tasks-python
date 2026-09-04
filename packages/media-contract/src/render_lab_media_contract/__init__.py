"""Registration-free, JSON-safe media handoff contracts."""

import base64
import binascii
import math
from typing import Literal, NotRequired, TypedDict
from urllib.parse import urlsplit

from render_lab_tasks_core.bounded import (
    MAX_INLINE_MEDIA_BYTES as MAX_INLINE_MEDIA_BYTES,
)
from render_lab_tasks_core.bounded import (
    assert_byte_limit,
    validate_byte_limit,
)

DEFAULT_TRANSFER_MAX_BYTES = 104_857_600


class UrlMediaSource(TypedDict):
    kind: Literal["url"]
    url: str
    headers: NotRequired[dict[str, str]]


class DataUriMediaSource(TypedDict):
    kind: Literal["dataUri"]
    dataUri: str
    contentType: str
    byteCount: float


MediaSource = UrlMediaSource | DataUriMediaSource


class MediaDestination(TypedDict):
    kind: Literal["signedPut"]
    reference: str
    url: str
    headers: NotRequired[dict[str, str]]
    maxBytes: float
    expiresAt: NotRequired[str]


class MediaMetadata(TypedDict):
    contentType: str
    byteCount: float | None
    truncated: bool


class UrlMediaResult(TypedDict):
    kind: Literal["url"]
    url: str
    expiresAt: NotRequired[str]
    metadata: MediaMetadata


class Base64MediaResult(TypedDict):
    kind: Literal["base64"]
    base64: str
    metadata: MediaMetadata


class UploadedMediaResult(TypedDict):
    kind: Literal["uploaded"]
    reference: str
    metadata: MediaMetadata


MediaResult = UrlMediaResult | Base64MediaResult | UploadedMediaResult


def assert_inline_byte_count(byte_count: float) -> None:
    if byte_count > MAX_INLINE_MEDIA_BYTES:
        raise ValueError(
            f"Inline media is {byte_count} bytes, above the {MAX_INLINE_MEDIA_BYTES}-byte "
            "inline limit. Return a URL result or provide a signed PUT destination for large media."
        )
    validate_byte_limit(byte_count, MAX_INLINE_MEDIA_BYTES)


def assert_media_source(source: MediaSource) -> None:
    if source["kind"] == "url":
        try:
            parsed = urlsplit(source["url"])
            if not parsed.scheme or (parsed.scheme == "https" and not parsed.hostname):
                raise ValueError("missing scheme or host")
            _ = parsed.port
        except ValueError:
            # Source URLs can also contain signed credentials.
            raise ValueError("Media source url is not a valid URL.") from None
        if parsed.scheme != "https":
            raise ValueError(
                f"Media source url must use HTTPS, received {parsed.scheme}:. "
                "Use an HTTPS URL or a bounded data URI."
            )
    elif source["kind"] == "dataUri":
        prefix = f"data:{source['contentType']};base64,"
        if not source["dataUri"].startswith(prefix):
            raise ValueError(f'Data URI media must start with "{prefix}".')
        payload = source["dataUri"][len(prefix) :]
        # Reject oversized input before allocating its decoded representation.
        if len(payload) > 4 * ((MAX_INLINE_MEDIA_BYTES + 2) // 3):
            raise ValueError("Inline media exceeds the 1048576-byte limit; use a URL source.")
        try:
            decoded = base64.b64decode(payload, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError("Data URI media must contain valid base64.") from None
        assert_byte_limit("Inline media", decoded, MAX_INLINE_MEDIA_BYTES)
        if len(decoded) != source["byteCount"]:
            raise ValueError(
                f"Data URI media byteCount {source['byteCount']} does not match "
                f"the decoded length {len(decoded)}."
            )
        assert_inline_byte_count(source["byteCount"])
    else:
        raise ValueError("Unhandled media source kind.")


def assert_media_destination(destination: MediaDestination) -> None:
    if destination["kind"] != "signedPut":
        raise ValueError("Unhandled media destination kind.")
    if not destination["reference"].strip():
        raise ValueError("Media destination reference must be a nonempty, nonsecret identifier.")
    limit = destination["maxBytes"]
    if isinstance(limit, bool) or not math.isfinite(limit) or limit <= 0 or int(limit) != limit:
        raise ValueError(
            f"Media destination maxBytes must be a positive integer, received {limit}."
        )
    try:
        parsed = urlsplit(destination["url"])
        if not parsed.scheme or (parsed.scheme == "https" and not parsed.hostname):
            raise ValueError("missing scheme or host")
        _ = parsed.port
    except ValueError:
        raise ValueError("Media destination url is not a valid URL.") from None
    if parsed.scheme != "https":
        raise ValueError("Media destination url must use HTTPS.")
