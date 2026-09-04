"""Registration-free cloudinary webhook verification and event mapping."""

from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Callable

from render_lab_tasks_core.signatures import safe_equal, within_window
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_cloudinary_signature(
    secret: str,
    raw_body: str,
    timestamp: str | None,
    signature: str | None,
    *,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 7200,
) -> bool:
    clock = now if now is not None else lambda: time.time() * 1000
    if (
        not signature
        or not timestamp
        or not within_window(timestamp, clock() / 1000, tolerance_seconds)
    ):
        return False
    return safe_equal(signature, hashlib.sha1((raw_body + timestamp + secret).encode()).hexdigest())


def cloudinary_adapter(
    on_event: OnEvent,
    *,
    api_secret: str | None = None,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 7200,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = api_secret if api_secret is not None else os.getenv("CLOUDINARY_API_SECRET")
        return bool(key) and verify_cloudinary_signature(
            key or "",
            req["rawBody"],
            req["headers"].get("x-cld-timestamp"),
            req["headers"].get("x-cld-signature"),
            now=now,
            tolerance_seconds=tolerance_seconds,
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        return on_event(
            {
                "notificationType": (
                    fields.get("notification_type")
                    if fields.get("notification_type") is not None
                    else ""
                ),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
