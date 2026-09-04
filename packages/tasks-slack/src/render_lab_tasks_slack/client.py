"""Lazy Slack adapters. The caller owns injected HTTP clients."""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Protocol

import httpx

from .types import ThreadRef, WebhookPayload, WebMessageInput


class SlackPort(Protocol):
    async def post(self, payload: WebhookPayload) -> bool: ...


class SlackWebPort(Protocol):
    async def post_message(self, input: WebMessageInput) -> ThreadRef: ...


@dataclass(frozen=True)
class SlackDeps:
    slack: SlackPort
    web: SlackWebPort | None = None


class SlackWebhook:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.http = http
        self.env = os.environ if env is None else env

    async def post(self, payload: WebhookPayload) -> bool:
        url = self.env.get("SLACK_WEBHOOK_URL")
        if not url:
            channel = f" {payload['channel']}" if payload.get("channel") else ""
            print(f"[slack{channel}] {payload['text']}")
            return False
        body = {key: value for key, value in payload.items() if key != "channel"}
        try:
            response = await self.http.post(url, json=body)
        except httpx.HTTPError:
            # HTTPX status/transport errors can include the secret-bearing URL.
            raise RuntimeError("Slack webhook transport failed") from None
        if not response.is_success:
            raise RuntimeError(f"Slack webhook HTTP {response.status_code}")
        return True


class SlackWebAPI:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.http = http
        self.env = os.environ if env is None else env

    async def post_message(self, input: WebMessageInput) -> ThreadRef:
        token = self.env.get("SLACK_BOT_TOKEN")
        if not token:
            raise ValueError("SLACK_BOT_TOKEN is required for Slack Web API tasks")
        response = await self.http.post(
            "https://slack.com/api/chat.postMessage",
            json=input,
            headers={"Authorization": f"Bearer {token}"},
        )
        response.raise_for_status()
        data = response.json()
        if not data.get("ok"):
            raise RuntimeError(f"Slack API chat.postMessage error: {data.get('error', 'unknown')}")
        return {"channel": data["channel"], "ts": data["ts"]}


@asynccontextmanager
async def slack_dependencies(deps: SlackDeps | None) -> AsyncIterator[SlackDeps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield SlackDeps(
                slack=SlackWebhook(http),
                web=SlackWebAPI(http) if os.environ.get("SLACK_BOT_TOKEN") else None,
            )
