"""Registration-free elevenlabs webhook verification and event mapping."""

from __future__ import annotations

import os
import time
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal, signature_parts, within_window
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_elevenlabs_signature(
    secret: str,
    raw_body: str,
    signature: str | None,
    *,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 1800,
) -> bool:
    clock = now if now is not None else (lambda: time.time() * 1000)
    parts = signature_parts(signature)
    timestamp = parts.get("t", [""])[-1]
    signatures = parts.get("v0", [])
    if (
        not timestamp
        or not signatures
        or not within_window(timestamp, clock() / 1000, tolerance_seconds)
    ):
        return False
    expected = digest(secret, f"{timestamp}.{raw_body}")
    return safe_equal(signatures[-1], expected)


def elevenlabs_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 1800,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("ELEVENLABS_WEBHOOK_SECRET")
        return bool(key) and (
            verify_elevenlabs_signature(
                key or "",
                req["rawBody"],
                req["headers"].get("elevenlabs-signature"),
                now=now,
                tolerance_seconds=tolerance_seconds,
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        return on_event(
            {
                "type": (fields.get("type") if fields.get("type") is not None else ""),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
