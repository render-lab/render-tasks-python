"""One-attempt async HTTP transport with lazy authentication."""

import inspect
import json
import math
from collections.abc import Awaitable, Callable, Mapping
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


class HttpClient:
    def __init__(
        self,
        http: httpx.AsyncClient,
        base_url: str | Callable[[], str],
        *,
        auth: Auth | None = None,
        label: str = "HTTP",
    ) -> None:
        self.http, self.base_url, self.auth, self.label = http, base_url, auth, label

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
        response = await self.http.request(method, base + path, headers=merged, content=content)
        if not response.is_success:
            raise ApiError(
                response.status_code,
                f"{self.label} {path} failed: {response.status_code} {response.text}".strip(),
            )
        if response_type == "text":
            return response.text
        try:
            return loads_json(response.content)
        except ValueError:
            return None
