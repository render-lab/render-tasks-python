"""Registration-free slack webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_slack_signature(
    secret: str, raw_body: str, timestamp: str | None, signature: str | None
) -> bool:
    return bool(timestamp and signature) and safe_equal(
        signature, "v0=" + digest(secret, f"v0:{timestamp}:{raw_body}")
    )


def slack_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("SLACK_SIGNING_SECRET")
        return bool(key) and (
            verify_slack_signature(
                key or "",
                req["rawBody"],
                req["headers"].get("x-slack-request-timestamp"),
                req["headers"].get("x-slack-signature"),
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        event = fields.get("event")
        inner_type = event.get("type") if isinstance(event, dict) else None
        return on_event(
            {
                "type": inner_type
                if inner_type is not None
                else (fields.get("type") if fields.get("type") is not None else ""),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
