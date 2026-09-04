"""Async HTTP transport with lazy authentication; one attempt unless explicitly configured."""

import asyncio
import inspect
import json
import math
import random
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote, urlencode

import httpx

_MISSING = object()
type Auth = Callable[[], Mapping[str, str] | Awaitable[Mapping[str, str]]]


class ApiError(RuntimeError):
    def __init__(self, status: int, message: str) -> None:
        self.status = status
        super().__init__(message)


def is_retryable(status: int) -> bool:
    return status == 429 or status >= 500


def js_string(value: Any) -> str:
    """String conversion for JSON values used by TS URLSearchParams/paths."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        if value.is_integer():
            return str(int(value))
    if isinstance(value, list):
        return ",".join("" if item is None else js_string(item) for item in value)
    if isinstance(value, dict):
        return "[object Object]"
    return str(value)


def enc(value: str | int | float) -> str:
    return quote(js_string(value), safe="~()*!.'-")


def query(values: Mapping[str, Any]) -> str:
    return urlencode({key: js_string(value) for key, value in values.items()})


def nullish(value: Any, default: Any) -> Any:
    """JS ?? preserves false, zero, and empty strings/collections."""
    return default if value is None else value


def pick(value: Mapping[str, Any], *keys: str) -> dict[str, Any]:
    """Preserve explicit null while omitting absent JSON properties."""
    return {key: value[key] for key in keys if key in value}


def required(env: Mapping[str, str], key: str) -> str:
    value = env.get(key)
    if not value:
        raise ValueError(f"{key} is required")
    return value


def loads_json(value: str | bytes) -> Any:
    """Decode JSON without Python's nonstandard NaN/Infinity extensions."""

    def invalid_constant(value: str) -> Any:
        raise ValueError(f"Invalid JSON number: {value}")

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("JSON number exceeds finite range")
        return parsed

    return json.loads(value, parse_constant=invalid_constant, parse_float=finite_float)


async def _sleep_ms(milliseconds: float) -> None:
    await asyncio.sleep(milliseconds / 1000)


@dataclass(frozen=True)
class HttpRetryOptions:
    """Explicit bounded response retries; omitted by every pack's default client."""

    max_retries: int
    base_delay_ms: float
    max_delay_ms: float = 30_000
    sleep: Callable[[float], Awaitable[None]] = _sleep_ms
    random: Callable[[], float] = random.random

    def __post_init__(self) -> None:
        if self.max_retries < 0 or not isinstance(self.max_retries, int):
            raise ValueError("max_retries must be a nonnegative integer")
        if any(
            not math.isfinite(value) or value < 0
            for value in [self.base_delay_ms, self.max_delay_ms]
        ):
            raise ValueError("Retry delays must be finite and nonnegative")

    def delay(self, attempt: int, response: httpx.Response) -> float:
        value = response.headers.get("retry-after", "").strip()
        if value.isascii() and value.isdigit():
            return float(value) * 1000
        if value:
            try:
                return max(0, parsedate_to_datetime(value).timestamp() - time.time()) * 1000
            except (ValueError, TypeError, OverflowError):
                pass
        try:
            ceiling = min(self.max_delay_ms, self.base_delay_ms * 2.0**attempt)
        except OverflowError:
            ceiling = self.max_delay_ms
        return self.random() * ceiling


async def throw_if_not_ok(response: httpx.Response, label: str) -> None:
    """Report HTTP failure even when its response body cannot be read."""
    if response.is_success:
        return
    try:
        await response.aread()
        detail = response.text
    except Exception:
        detail = ""
    raise ApiError(response.status_code, f"{label} failed: {response.status_code} {detail}".strip())


class HttpClient:
    def __init__(
        self,
        http: httpx.AsyncClient,
        base_url: str | Callable[[], str],
        *,
        auth: Auth | None = None,
        label: str = "HTTP",
        retry: HttpRetryOptions | None = None,
    ) -> None:
        self.http, self.base_url, self.auth, self.label = http, base_url, auth, label
        self.retry = retry

    async def call(
        self,
        path: str,
        *,
        method: str = "GET",
        body: Any = _MISSING,
        raw_body: str | bytes | None = None,
        headers: Mapping[str, str] | None = None,
        response_type: str = "json",
    ) -> Any:
        base = self.base_url() if callable(self.base_url) else self.base_url
        auth = self.auth() if self.auth else {}
        if inspect.isawaitable(auth):
            auth = await auth
        merged = httpx.Headers({"content-type": "application/json"})
        merged.update(auth)
        merged.update(headers or {})
        content = raw_body
        if raw_body is None and body is not _MISSING:
            content = json.dumps(body, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        attempt = 0
        while True:
            response = await self.http.request(method, base + path, headers=merged, content=content)
            if (
                self.retry is None
                or not is_retryable(response.status_code)
                or attempt >= self.retry.max_retries
            ):
                break
            delay = self.retry.delay(attempt, response)
            if delay > self.retry.max_delay_ms:
                break
            await response.aclose()
            await self.retry.sleep(delay)
            attempt += 1
        await throw_if_not_ok(response, f"{self.label} {path}")
        if response_type == "text":
            return response.text
        try:
            return loads_json(response.content)
        except ValueError:
            return None
