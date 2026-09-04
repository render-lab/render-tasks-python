"""Byte budgets for JSON-compatible task artifacts."""

import base64
import json
from typing import Any, Literal, TypedDict

MAX_TEXT_BYTES = 1_048_576
MAX_BINARY_BYTES = 2_097_152
MAX_INLINE_MEDIA_BYTES = 1_048_576


class BoundedText(TypedDict):
    text: str
    byteCount: int
    returnedBytes: int
    maxBytes: int
    truncated: bool


class BoundedBinary(TypedDict):
    base64: str
    contentType: str
    byteCount: int
    maxBytes: int
    truncated: Literal[False]


def validate_byte_limit(max_bytes: int | float, ceiling: int) -> int:
    if (
        isinstance(max_bytes, bool)
        or not isinstance(max_bytes, (int, float))
        or not 1 <= max_bytes <= ceiling
        or int(max_bytes) != max_bytes
    ):
        raise ValueError(
            f"maxBytes must be an integer between 1 and {ceiling}, received {max_bytes}. "
            "Lower the query scope or request fewer records."
        )
    return int(max_bytes)


def assert_byte_limit(name: str, value: bytes, max_bytes: int) -> None:
    if len(value) > max_bytes:
        raise ValueError(
            f"{name} is {len(value)} bytes, above the maxBytes limit of {max_bytes}. "
            "Narrow the request or write it to an external destination and return a reference."
        )


def bounded_text(value: str, max_bytes: int | float) -> BoundedText:
    limit = validate_byte_limit(max_bytes, MAX_TEXT_BYTES)
    encoded = value.encode("utf-8")
    text = encoded[:limit].decode("utf-8", errors="ignore")
    return {
        "text": text,
        "byteCount": len(encoded),
        "returnedBytes": len(text.encode()),
        "maxBytes": limit,
        "truncated": len(encoded) > limit,
    }


def bounded_binary(value: bytes, content_type: str, max_bytes: int | float) -> BoundedBinary:
    limit = validate_byte_limit(max_bytes, MAX_BINARY_BYTES)
    assert_byte_limit("Binary output", value, limit)
    return {
        "base64": base64.b64encode(value).decode(),
        "contentType": content_type,
        "byteCount": len(value),
        "maxBytes": limit,
        "truncated": False,
    }


def assert_json_limit(name: str, value: Any, limit: int = MAX_TEXT_BYTES) -> None:
    assert_byte_limit(
        name,
        json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode(),
        limit,
    )
