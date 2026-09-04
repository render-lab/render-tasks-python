"""Registration-free replicate webhook verification and event mapping."""

from __future__ import annotations

import base64
import binascii
import os
import time
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal, within_window
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_replicate_signature(
    secret: str,
    raw_body: str,
    headers: dict[str, str | None],
    *,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 300,
) -> bool:
    timestamp, identifier, signature = (
        headers.get("timestamp"),
        headers.get("id"),
        headers.get("signature"),
    )
    clock = now if now is not None else lambda: time.time() * 1000
    if (
        not timestamp
        or not identifier
        or not signature
        or not within_window(timestamp, int(clock() / 1000), tolerance_seconds)
    ):
        return False
    raw_key = secret.removeprefix("whsec_")
    try:
        key = base64.b64decode(raw_key + "=" * (-len(raw_key) % 4), altchars=b"-_")
    except (ValueError, binascii.Error):
        return False
    expected = digest(key, f"{identifier}.{timestamp}.{raw_body}", encoding="base64")
    return any(
        safe_equal(entry[3:], expected) for entry in signature.split(" ") if entry.startswith("v1,")
    )


def replicate_adapter(
    on_event: OnEvent,
    *,
    secret: str | None = None,
    now: Callable[[], float] | None = None,
    tolerance_seconds: float = 300,
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("REPLICATE_WEBHOOK_SIGNING_SECRET")
        return bool(key) and (
            verify_replicate_signature(
                key or "",
                req["rawBody"],
                {
                    "id": req["headers"].get("webhook-id"),
                    "timestamp": req["headers"].get("webhook-timestamp"),
                    "signature": req["headers"].get("webhook-signature"),
                },
                now=now,
                tolerance_seconds=tolerance_seconds,
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        headers = ctx["headers"]
        return on_event({"webhookId": headers.get("webhook-id", ""), "payload": payload})

    return Adapter(verify, map_event)
