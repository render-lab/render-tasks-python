"""Registration-free strapi webhook verification and event mapping."""

from __future__ import annotations

import os
import re
from collections.abc import Callable

from render_lab_tasks_core.signatures import safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def strapi_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    header: str = "authorization",
    bearer: bool | None = None,
) -> Adapter:
    header_name = header.lower()
    expect_bearer = header_name == "authorization" if bearer is None else bearer

    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("STRAPI_WEBHOOK_SECRET")
        raw = req["headers"].get(header_name)
        if not key or not raw:
            return False
        value = re.sub(r"^Bearer\s+", "", raw, flags=re.IGNORECASE) if expect_bearer else raw
        return safe_equal(value, key)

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
