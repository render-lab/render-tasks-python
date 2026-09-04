"""Registration-free datadog webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_datadog_shared_secret(secret: str, token: str | None) -> bool:
    return bool(token) and safe_equal(token, secret)


def datadog_shared_secret_adapter(
    on_event: OnEvent, *, secret: str | None = None, header_name: str = "x-render-webhook-secret"
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("DATADOG_WEBHOOK_SECRET")
        return bool(key) and (
            verify_datadog_shared_secret(key or "", req["headers"].get(header_name.lower()))
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        return on_event({"payload": payload})

    return Adapter(verify, map_event)
