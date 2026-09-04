"""Small ASGI dispatch application with bounded request bodies."""

from __future__ import annotations

import hmac
import json
import os
from collections.abc import Awaitable, Callable, Mapping
from typing import Any
from urllib.parse import parse_qs

from .cron import parse_args
from .dispatch import render_dispatcher
from .types import Json, WebhookAdapter, WorkflowDispatcher

type Message = dict[str, Any]
type Receive = Callable[[], Awaitable[Message]]
type Send = Callable[[Message], Awaitable[None]]


async def _body(receive: Receive, maximum: int) -> str | None:
    chunks: list[bytes] = []
    size = 0
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            raise ConnectionError("Client disconnected")
        chunk: bytes = message.get("body", b"")
        size += len(chunk)
        if size > maximum:
            return None
        chunks.append(chunk)
        if not message.get("more_body", False):
            return b"".join(chunks).decode("utf-8", errors="replace")


async def _respond(send: Send, status: int, body: Json = None, *, text: bool = False) -> None:
    data = (
        b""
        if status == 204
        else (
            str(body).encode()
            if text
            else json.dumps(body, allow_nan=False, separators=(",", ":")).encode()
        )
    )
    content_type = b"text/plain; charset=UTF-8" if text else b"application/json"
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", content_type),
                (b"content-length", str(len(data)).encode()),
            ],
        }
    )
    await send({"type": "http.response.body", "body": data})


class DispatchServer:
    def __init__(
        self,
        *,
        workflow_slug: str | None = None,
        token: str | None = None,
        webhooks: Mapping[str, WebhookAdapter] | None = None,
        dispatcher: WorkflowDispatcher | None = None,
        wait_timeout_ms: float = 25_000,
        max_body_bytes: int = 1_048_576,
    ) -> None:
        if max_body_bytes < 0:
            raise ValueError("max_body_bytes must be nonnegative")
        self.slug = workflow_slug if workflow_slug is not None else os.getenv("WORKFLOW_SLUG")
        self.token = token if token is not None else os.getenv("DISPATCH_TOKEN")
        self.webhooks = dict(webhooks or {})
        self.dispatcher = (
            dispatcher if dispatcher is not None else render_dispatcher(slug=self.slug or "")
        )
        self.wait_timeout_ms = wait_timeout_ms
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Message, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            while True:
                message = await receive()
                if message["type"] == "lifespan.startup":
                    await send({"type": "lifespan.startup.complete"})
                elif message["type"] == "lifespan.shutdown":
                    await send({"type": "lifespan.shutdown.complete"})
                    return
        if scope["type"] != "http":
            raise ValueError("Only HTTP and lifespan ASGI scopes are supported")
        path = scope["path"]
        if path == "/healthz" and scope["method"] == "GET":
            await _respond(send, 200, "ok", text=True)
            return
        parts = path.split("/")
        generic = len(parts) == 3 and parts[1] == "tasks" and bool(parts[2])
        adapter = (
            self.webhooks.get(parts[2]) if len(parts) == 3 and parts[1] == "webhooks" else None
        )
        if scope["method"] != "POST" or not (generic or adapter):
            await _respond(send, 404, {"error": "not found"})
            return
        headers = {
            k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])
        }
        if generic:
            header = headers.get("authorization", "")
            if (
                not self.token
                or not header.startswith("Bearer ")
                or not hmac.compare_digest(header[7:].encode(), self.token.encode())
            ):
                await _respond(send, 401, {"error": "unauthorized"})
                return
        if not self.slug:
            await _respond(send, 500, {"error": "WORKFLOW_SLUG not configured"})
            return
        raw = await _body(receive, self.max_body_bytes)
        if raw is None:
            await _respond(send, 413, {"error": "payload too large"})
            return
        if adapter is not None and not adapter.verify({"headers": headers, "rawBody": raw}):
            await _respond(send, 401, {"error": "invalid signature"})
            return
        try:
            args = parse_args(raw)
            body = json.loads(raw) if raw else {}
        except (ValueError, TypeError):
            await _respond(send, 400, {"error": "invalid JSON body"})
            return
        task = parts[2]
        if adapter is not None:
            mapped = adapter.map({"headers": headers, "body": body})
            if mapped is None:
                await _respond(send, 204)
                return
            task, args = mapped["task"], mapped["args"]
        try:
            wait = parse_qs(scope.get("query_string", b"").decode()).get("wait", [""])[0]
            if generic and wait in {"1", "true"}:
                result = await self.dispatcher.run(task, args, self.wait_timeout_ms)
                output: dict[str, Json] = {"runId": result["runId"], "status": result["status"]}
                if result["timedOut"]:
                    output["status"] = "running"
                elif "results" in result:
                    output["results"] = result["results"]
                await _respond(send, 202 if result["timedOut"] else 200, output)
            else:
                started = await self.dispatcher.start(task, args)
                await _respond(send, 202, {"runId": started["runId"]})
        except Exception as error:
            await _respond(send, 502, {"error": "dispatch failed", "detail": str(error)})


def create_dispatch_server(
    *,
    workflow_slug: str | None = None,
    token: str | None = None,
    webhooks: Mapping[str, WebhookAdapter] | None = None,
    dispatcher: WorkflowDispatcher | None = None,
    wait_timeout_ms: float = 25_000,
    max_body_bytes: int = 1_048_576,
) -> DispatchServer:
    return DispatchServer(
        workflow_slug=workflow_slug,
        token=token,
        webhooks=webhooks,
        dispatcher=dispatcher,
        wait_timeout_ms=wait_timeout_ms,
        max_body_bytes=max_body_bytes,
    )


def serve_dispatch_server(*, port: int | None = None, **options: Any) -> None:
    """Serve until shutdown; Python's Uvicorn runner owns the event loop."""
    import uvicorn

    uvicorn.run(
        create_dispatch_server(**options),
        host="0.0.0.0",
        port=port if port is not None else int(os.getenv("PORT", "3000")),
    )
