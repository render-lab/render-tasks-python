"""Registration-free intercom webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_intercom_signature(secret: str, raw_body: str, signature: str | None) -> bool:
    if not signature:
        return False
    expected = "sha1=" + digest(secret, raw_body, algorithm="sha1", encoding="hex")
    return safe_equal(signature, expected)


def intercom_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("INTERCOM_CLIENT_SECRET")
        return bool(key) and (
            verify_intercom_signature(
                key or "", req["rawBody"], req["headers"].get("x-hub-signature")
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        return on_event(
            {
                "topic": (fields.get("topic") if fields.get("topic") is not None else ""),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
