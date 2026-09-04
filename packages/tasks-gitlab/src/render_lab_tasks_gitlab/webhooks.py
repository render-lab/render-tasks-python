"""Registration-free gitlab webhook verification and event mapping."""

from __future__ import annotations

import os
from collections.abc import Callable

from render_lab_tasks_core.signatures import safe_equal
from render_lab_triggers.types import Adapter, Json, WebhookContext, WebhookDispatch, WebhookRequest

type OnEvent = Callable[[dict[str, Json]], WebhookDispatch | None]


def verify_gitlab_token(secret: str, token: str | None) -> bool:
    return bool(token) and safe_equal(token, secret)


def gitlab_adapter(
    on_event: OnEvent, *, secret: str | None = None, header_name: str = "x-gitlab-token"
) -> Adapter:
    def verify(req: WebhookRequest) -> bool:
        key = secret if secret is not None else os.getenv("GITLAB_WEBHOOK_SECRET")
        return bool(key) and (
            verify_gitlab_token(key or "", req["headers"].get(header_name.lower()))
        )

    def map_event(ctx: WebhookContext) -> WebhookDispatch | None:
        payload = ctx["body"] if ctx["body"] is not None else {}
        headers = ctx["headers"]
        return on_event({"event": headers.get("x-gitlab-event", ""), "payload": payload})

    return Adapter(verify, map_event)
