"""Registration-free launchdarkly webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_launchdarkly_signature(secret: str, raw_body: str, signature: str | None) -> bool:
    if not signature:
        return False
    expected = "" + digest(secret, raw_body, algorithm="sha256", encoding="hex")
    return safe_equal(signature.strip().lower(), expected)


def launchdarkly_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("LAUNCHDARKLY_WEBHOOK_SECRET")
        return bool(key) and (
            verify_launchdarkly_signature(
                key or "", req["rawBody"], req["headers"].get("x-ld-signature")
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        return on_event({"payload": payload})

    return Adapter(verify, map_event)
