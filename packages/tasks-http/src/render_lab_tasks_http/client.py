"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import hmac
import json
import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.bounded import MAX_INLINE_MEDIA_BYTES, assert_byte_limit
from render_lab_tasks_core.http import ApiError, loads_json, pick, query

from . import types as t

_MISSING = object()


def dot_path(value: Any, path: str) -> Any:
    if not path:
        return value
    for part in path.split("."):
        if isinstance(value, dict):
            value = value.get(part, _MISSING)
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return _MISSING
    return value


def json_equal(left: Any, right: Any) -> bool:
    """JSON.stringify equality: JS numbers, boolean distinction, and object order."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return float(left) == float(right)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            json_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, dict) and isinstance(right, dict):

        def keys(value: dict[str, Any]) -> list[str]:
            indices = [
                k
                for k in value
                if k.isascii() and k.isdigit() and str(int(k)) == k and int(k) < 4294967295
            ]
            return sorted(indices, key=int) + [k for k in value if k not in indices]

        return keys(left) == keys(right) and all(json_equal(v, right[k]) for k, v in left.items())
    return type(left) is type(right) and left == right


class Port(Protocol):
    async def download(self, input: t.DownloadInput) -> t.DownloadResult: ...
    async def graphql(self, input: t.GraphqlInput) -> t.GraphqlResult: ...
    async def paginate(self, input: t.PaginateInput) -> t.PaginateResult: ...
    async def poll(self, input: t.PollInput) -> t.PollResult: ...
    async def request(self, input: t.RequestInput) -> t.RequestResult: ...
    async def webhook_verify(self, input: t.WebhookVerifyInput) -> t.WebhookVerifyResult: ...


@dataclass(frozen=True)
class Deps:
    http: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http

    async def _fetch(self, input: Mapping[str, Any], *, check: bool = True) -> httpx.Response:
        url = input["url"]
        if input.get("query"):
            url += ("&" if "?" in url else "?") + query(input["query"])
        headers = httpx.Headers(input.get("headers", {}))
        body = input.get("body")
        if "body" in input and not isinstance(body, str):
            body = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            if "content-type" not in headers:
                headers["content-type"] = "application/json"
        response = await self.http.request(
            input.get("method", "GET"), url, headers=headers, content=body, follow_redirects=True
        )
        if check and response.status_code >= 500:
            raise ApiError(
                response.status_code,
                f"http.request {input.get('method', 'GET')} {url} failed: "
                f"{response.status_code} {response.text}".strip(),
            )
        return response

    async def request(self, input: t.RequestInput) -> t.RequestResult:
        response = await self._fetch(input)
        result: t.RequestResult = {
            "status": response.status_code,
            "ok": response.is_success,
            "headers": dict(response.headers),
            "body": response.text,
        }
        if "application/json" in response.headers.get("content-type", "").lower():
            try:
                result["json"] = loads_json(response.content)
            except ValueError:
                pass
        return result

    async def poll(self, input: t.PollInput) -> t.PollResult:
        response = await self._fetch(input, check=False)
        match = input["until"]
        result: t.PollResult = {
            "status": response.status_code,
            "body": response.text,
            "matched": True,
        }
        parsed: Any = _MISSING
        try:
            if "application/json" not in response.headers.get("content-type", "").lower():
                raise ValueError("Not JSON")
            parsed = loads_json(response.content)
            result["json"] = parsed
        except ValueError:
            pass
        matches = bool(match)
        if "status" in match:
            matches = matches and response.status_code == match["status"]
        if "jsonEquals" in match:
            condition = match["jsonEquals"]
            value = dot_path(parsed, condition["path"])
            matches = matches and value is not _MISSING and json_equal(value, condition["value"])
        if not matches:
            raise RuntimeError(f"http.poll: condition not met (status {response.status_code})")
        return result

    async def graphql(self, input: t.GraphqlInput) -> t.GraphqlResult:
        response = await self._fetch(
            {
                "url": input["url"],
                "method": "POST",
                "headers": input.get("headers", {}),
                "body": pick(input, "query", "variables", "operationName"),
            }
        )
        try:
            data = loads_json(response.content)
        except ValueError:
            data = {}
        return cast(t.GraphqlResult, pick(data if isinstance(data, dict) else {}, "data", "errors"))

    async def paginate(self, input: t.PaginateInput) -> t.PaginateResult:
        url = input["url"]
        pages: list[t.Json] = []
        items: list[t.Json] = []
        count = 0
        while url and count < input.get("maxPages", 10):
            args: dict[str, Any] = {"url": url, "headers": input.get("headers", {})}
            if count == 0:
                args["query"] = input.get("query", {})
            response = await self._fetch(args)
            try:
                parsed = loads_json(response.content)
                pages.append(parsed)
                if "itemsPath" in input:
                    found = dot_path(parsed, input["itemsPath"])
                    if isinstance(found, list):
                        items.extend(found)
            except ValueError:
                pass
            url = ""
            for link in response.headers.get("link", "").split(","):
                found_link = re.search(r"<([^>]+)>\s*;\s*(.+)", link)
                if found_link and re.search(r'rel\s*=\s*"?\s*next\s*"?', found_link[2], re.I):
                    url = found_link[1]
                    break
            count += 1
        return {
            "pages": pages,
            "items": items,
            "count": len(items) if "itemsPath" in input else len(pages),
        }

    async def download(self, input: t.DownloadInput) -> t.DownloadResult:
        response = await self._fetch(input)
        data = response.text.encode("utf-8")
        assert_byte_limit("http.download content", data, MAX_INLINE_MEDIA_BYTES)
        return {
            "url": input["url"],
            "status": response.status_code,
            "contentType": response.headers.get("content-type", ""),
            "base64": base64.b64encode(data).decode(),
            "bytes": len(data),
        }

    async def webhook_verify(self, input: t.WebhookVerifyInput) -> t.WebhookVerifyResult:
        algorithm = input.get("algorithm", "sha256")
        if algorithm not in ("sha256", "sha1"):
            raise ValueError("algorithm must be sha256 or sha1")
        digest = hmac.new(input["secret"].encode(), input["payload"].encode(), algorithm)
        signature = (
            digest.hexdigest()
            if input.get("scheme", "hex") == "hex"
            else base64.b64encode(digest.digest()).decode()
        )
        return {"valid": hmac.compare_digest(signature.encode(), input["signature"].encode())}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(http=Client(http))


HttpPort = Port
HttpClient = Client
HttpDeps = Deps
