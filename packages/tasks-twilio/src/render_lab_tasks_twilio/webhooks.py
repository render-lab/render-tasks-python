"""Registration-free twilio webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Literal

from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

from .webhook_validation import verify_twilio_request as verify_twilio_request

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def twilio_adapter(
    on_event: OnEvent,
    *,
    url: str,
    auth_token: str | None = None,
    content_type: Literal[
        "application/json", "application/x-www-form-urlencoded"
    ] = "application/x-www-form-urlencoded",
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = auth_token if auth_token is not None else os.getenv("TWILIO_AUTH_TOKEN")
        signature = req["headers"].get("x-twilio-signature")
        if not key or not signature:
            return False
        return verify_twilio_request(
            {
                "url": url,
                "signature": signature,
                "rawBody": req["rawBody"],
                "contentType": content_type,
            },
            key,
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        return on_event({"payload": payload})

    return Adapter(verify, map_event)
