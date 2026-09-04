"""Registration-free contentful webhook verification and event mapping."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable
from typing import TypedDict
from urllib.parse import quote

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


class CanonicalRequest(TypedDict):
    method: str
    path: str
    headers: dict[str, str]
    body: str


def compute_contentful_signature(
    secret: str, request: CanonicalRequest, signed_header_names: list[str]
) -> str:
    normalized = {k.lower().strip(): v.strip() for k, v in request["headers"].items()}
    picked = {
        key: normalized[key]
        for name in signed_header_names
        if (key := name.lower().strip()) in normalized
    }
    picked["x-contentful-signed-headers"] = ",".join(sorted(picked))
    headers = ";".join(f"{key}:{value}" for key, value in sorted(picked.items()))
    parts = request["path"].split("?")
    query = quote(parts[1], safe="~!*'()") if len(parts) > 1 and parts[1] else ""
    path = parts[0] + ("?" + query if query else "")
    path = quote(path, safe=";/?:@&=+$,#~!*'()-._")
    return digest(secret, "\n".join([request["method"], path, headers, request["body"]]))


def verify_contentful_request(
    secret: str,
    request: CanonicalRequest,
    ttl_seconds: float = 30,
    now: Callable[[], float] | None = None,
) -> bool:
    headers = {k.lower().strip(): v.strip() for k, v in request["headers"].items()}
    signature = headers.get("x-contentful-signature")
    names = [name for name in headers.get("x-contentful-signed-headers", "").split(",") if name]
    timestamp = re.match(r"^[+-]?\d+", headers.get("x-contentful-timestamp", ""))
    if not signature or not names or timestamp is None:
        return False
    now_ms = (now or (lambda: time.time() * 1000))()
    if ttl_seconds != 0 and now_ms - int(timestamp[0]) >= ttl_seconds * 1000:
        return False
    return safe_equal(signature, compute_contentful_signature(secret, request, names))


def contentful_adapter(
    on_event: OnEvent,
    *,
    path: str,
    secret: str | None = None,
    method: str = "POST",
    ttl_seconds: float = 30,
    now: Callable[[], float] | None = None,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("CONTENTFUL_WEBHOOK_SECRET")
        return bool(key) and verify_contentful_request(
            key or "",
            {"method": method, "path": path, "headers": req["headers"], "body": req["rawBody"]},
            ttl_seconds,
            now,
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        headers = ctx["headers"]
        return on_event(
            {
                "topic": headers.get("x-contentful-topic", headers.get("X-Contentful-Topic", "")),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
