"""Registration-free firecrawl webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import digest, safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_firecrawl_signature(secret: str, raw_body: str, signature: str | None) -> bool:
    if not signature:
        return False
    expected = "sha256=" + digest(secret, raw_body, algorithm="sha256", encoding="hex")
    return safe_equal(signature, expected)


def firecrawl_adapter(on_event: OnEvent, *, secret: str | None = None) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("FIRECRAWL_WEBHOOK_SECRET")
        return bool(key) and (
            verify_firecrawl_signature(
                key or "", req["rawBody"], req["headers"].get("x-firecrawl-signature")
            )
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        fields = payload if isinstance(payload, dict) else {}
        kind = fields.get("type")
        if not isinstance(kind, str):
            return None
        family, _, event = kind.partition(".")
        if family not in {"crawl", "batch_scrape", "extract"} or event not in {
            "started",
            "page",
            "completed",
            "failed",
            "cancelled",
        }:
            return None
        return on_event({"family": family, "event": event, "payload": payload})

    return Adapter(verify, map_event)
