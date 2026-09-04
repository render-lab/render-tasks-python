"""Registration-free exa webhook verification and event mapping."""

from __future__ import annotations

import os
import time
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal, signature_parts, within_window
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_exa_signature(
    secret: str,
    raw_body: str,
    signature: str | None,
    *,
    now_seconds: Callable[[], float] | None = None,
    tolerance_seconds: float = 300,
) -> bool:
    clock = now_seconds if now_seconds is not None else (lambda: int(time.time()))
    parts = signature_parts(signature)
    timestamp = parts.get("t", [""])[-1]
    signatures = parts.get("v1", [])
    if not timestamp or not signatures or not within_window(timestamp, clock(), tolerance_seconds):
        return False
    expected = digest(secret, f"{timestamp}.{raw_body}")
    return any(safe_equal(value, expected) for value in signatures)


def exa_websets_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    now_seconds: Callable[[], float] | None = None,
    tolerance_seconds: float = 300,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("EXA_WEBHOOK_SECRET")
        return bool(key) and (
            verify_exa_signature(
                key or "",
                req["rawBody"],
                req["headers"].get("exa-signature"),
                now_seconds=now_seconds,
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
