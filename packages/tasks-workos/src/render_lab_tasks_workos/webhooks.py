"""Registration-free workos webhook verification and event mapping."""

from __future__ import annotations

import os
import time
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal, signature_parts, within_window
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_workos_signature(
    secret: str,
    raw_body: str,
    signature: str | None,
    *,
    now: Callable[[], float] | None = None,
    tolerance_ms: float = 180000,
) -> bool:
    clock = now if now is not None else (lambda: time.time() * 1000)
    parts = signature_parts(signature)
    timestamp = parts.get("t", [""])[-1]
    signatures = parts.get("v1", [])
    if not timestamp or not signatures or not within_window(timestamp, clock(), tolerance_ms):
        return False
    expected = digest(secret, f"{timestamp}.{raw_body}")
    return any(safe_equal(value, expected) for value in signatures)


def workos_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    now: Callable[[], float] | None = None,
    tolerance_ms: float = 180000,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("WORKOS_WEBHOOK_SECRET")
        return bool(key) and (
            verify_workos_signature(
                key or "",
                req["rawBody"],
                req["headers"].get("workos-signature"),
                now=now,
                tolerance_ms=tolerance_ms,
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        return on_event(
            {
                "event": (fields.get("event") if fields.get("event") is not None else ""),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
