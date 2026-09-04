"""Registration-free sanity webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal, signature_parts
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_sanity_signature(secret: str, raw_body: str, signature: str | None) -> bool:
    parts = signature_parts(signature)
    timestamp = parts.get("t", [""])[-1]
    signatures = parts.get("v1", [])
    if not timestamp or not signatures:
        return False
    expected = digest(secret, f"{timestamp}.{raw_body}", encoding="base64url")
    return safe_equal(signatures[-1], expected)


def sanity_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("SANITY_WEBHOOK_SECRET")
        return bool(key) and (
            verify_sanity_signature(
                key or "", req["rawBody"], req["headers"].get("sanity-webhook-signature")
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        return on_event({"payload": payload})

    return Adapter(verify, map_event)
