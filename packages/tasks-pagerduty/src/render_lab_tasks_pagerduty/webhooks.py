"""Registration-free pagerduty webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_pagerduty_signature(secret: str, raw_body: str, signature: str | None) -> bool:
    expected = "v1=" + digest(secret, raw_body)
    return any(safe_equal(part.strip(), expected) for part in (signature or "").split(","))


def pagerduty_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("PAGERDUTY_WEBHOOK_SECRET")
        return bool(key) and (
            verify_pagerduty_signature(
                key or "", req["rawBody"], req["headers"].get("x-pagerduty-signature")
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        event = fields.get("event")
        event_type = event.get("event_type") if isinstance(event, dict) else None
        return on_event(
            {"eventType": event_type if event_type is not None else "", "payload": payload}
        )

    return Adapter(verify, map_event)
