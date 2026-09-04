"""Registration-free zendesk webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable
from datetime import UTC, datetime

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_zendesk_signature(
    secret: str,
    timestamp: str,
    raw_body: str,
    signature: str | None,
    max_age_seconds: float | None = None,
    now: datetime | None = None,
) -> bool:
    if not signature or not timestamp:
        return False
    if max_age_seconds is not None and now is not None:
        try:
            signed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if signed.tzinfo is None:
                signed = signed.replace(tzinfo=UTC)
            if abs((now - signed).total_seconds()) > max_age_seconds:
                return False
        except ValueError:
            return False
    return safe_equal(signature, digest(secret, timestamp + raw_body, encoding="base64"))


def zendesk_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    max_age_seconds: float = 300,
    now: Callable[[], datetime] | None = None,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("ZENDESK_WEBHOOK_SECRET")
        return bool(key) and (
            verify_zendesk_signature(
                key or "",
                req["headers"].get("x-zendesk-webhook-signature-timestamp", ""),
                req["rawBody"],
                req["headers"].get("x-zendesk-webhook-signature"),
                max_age_seconds,
                (now or (lambda: datetime.now(UTC)))(),
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        return on_event(
            {
                "event": (fields.get("type") if fields.get("type") is not None else ""),
                "payload": payload,
            }
        )

    return Adapter(verify, map_event)
