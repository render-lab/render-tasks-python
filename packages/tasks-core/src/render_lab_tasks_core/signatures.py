"""Pure signature mechanisms: no vendor contracts, environment, or task registry."""

import base64
import hashlib
import hmac
import math


def safe_equal(left: str | None, right: str) -> bool:
    return left is not None and hmac.compare_digest(left.encode(), right.encode())


def digest(
    secret: str | bytes, body: str, *, algorithm: str = "sha256", encoding: str = "hex"
) -> str:
    value = hmac.new(
        secret.encode() if isinstance(secret, str) else secret,
        body.encode(),
        getattr(hashlib, algorithm),
    ).digest()
    if encoding == "base64":
        return base64.b64encode(value).decode()
    if encoding == "base64url":
        return base64.urlsafe_b64encode(value).decode().rstrip("=")
    if encoding != "hex":
        raise ValueError(f"Unsupported digest encoding: {encoding}")
    return value.hex()


def signature_parts(header: str | None) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for part in (header or "").split(","):
        key, separator, value = part.partition("=")
        if separator:
            result.setdefault(key.strip(), []).append(value.strip())
    return result


def within_window(timestamp: str, now: float, tolerance: float) -> bool:
    try:
        value = float(timestamp)
    except ValueError:
        return False
    return math.isfinite(value) and abs(now - value) <= tolerance
