"""Lazy Slack adapters. The caller owns injected HTTP clients."""

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from . import types as t
from .types import ThreadRef, WebhookPayload, WebMessageInput


class SlackPort(Protocol):
    async def post(self, payload: WebhookPayload) -> bool: ...


class SlackWebPort(Protocol):
    async def post_message(self, input: WebMessageInput) -> ThreadRef: ...

    async def add_reaction(self, input: t.AddReactionInput) -> t.AddReactionResult: ...
    async def await_reaction(self, input: t.AwaitReactionInput) -> t.ReactionResult: ...
    async def await_reply(self, input: t.AwaitReplyInput) -> t.ReplyResult: ...
    async def get_permalink(self, input: t.GetPermalinkInput) -> t.PermalinkResult: ...
    async def list_channel_history(
        self, input: t.ListChannelHistoryInput
    ) -> list[t.ChannelMessage]: ...
    async def open_thread(self, input: t.OpenThreadInput) -> t.ThreadRef: ...
    async def schedule_message(self, input: t.ScheduleMessageInput) -> t.ScheduleMessageResult: ...
    async def update_message(self, input: t.UpdateMessageInput) -> t.ThreadRef: ...
    async def upload_file(self, input: t.UploadFileInput) -> t.UploadFileResult: ...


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

    async def _call(self, method: str, body: dict[str, Any], *, form: bool = False) -> Any:
        token = self.env.get("SLACK_BOT_TOKEN")
        if not token:
            raise ValueError("SLACK_BOT_TOKEN is required for Slack Web API tasks")
        headers = {"Authorization": f"Bearer {token}"}
        url = "https://slack.com/api/" + method
        if method in {
            "chat.getPermalink",
            "conversations.history",
            "conversations.replies",
            "reactions.get",
        }:
            response = await self.http.get(url, headers=headers, params=body)
        else:
            headers["Content-Type"] = (
                "application/x-www-form-urlencoded; charset=utf-8"
                if form
                else "application/json; charset=utf-8"
            )
            kwargs: dict[str, Any] = {"content": urlencode(body)} if form else {"json": body}
            response = await self.http.post(url, headers=headers, **kwargs)
        if not response.is_success:
            raise RuntimeError(f"Slack API {method}: HTTP {response.status_code} {response.text}")
        data = response.json()
        if not data.get("ok"):
            raise RuntimeError(f"Slack API {method} error: {data.get('error', 'unknown')}")
        return data

    async def post_message(self, input: WebMessageInput) -> ThreadRef:
        raw = await self._call("chat.postMessage", dict(input))
        return {"channel": raw["channel"], "ts": raw["ts"]}

    async def open_thread(self, input: t.OpenThreadInput) -> t.ThreadRef:
        raw = await self._call("chat.postMessage", dict(input))
        return {"channel": raw["channel"], "ts": raw["ts"]}

    async def update_message(self, input: t.UpdateMessageInput) -> t.ThreadRef:
        raw = await self._call("chat.update", dict(input))
        return {"channel": raw["channel"], "ts": raw["ts"]}

    async def await_reaction(self, input: t.AwaitReactionInput) -> t.ReactionResult:
        reaction = await self.get_reaction(input)
        if reaction is None:
            emoji = input.get("emoji")
            raise RuntimeError(
                f"No {emoji + ' ' if emoji else ''}reaction yet on {input['channel']}/{input['ts']}"
            )
        return reaction

    async def get_reaction(self, input: t.AwaitReactionInput) -> t.ReactionResult | None:
        raw = await self._call(
            "reactions.get", {"channel": input["channel"], "timestamp": input["ts"], "full": True}
        )
        reactions = (raw.get("message") or {}).get("reactions") or []
        match = next(
            (r for r in reactions if not input.get("emoji") or r["name"] == input["emoji"]), None
        )
        if match is None:
            return None
        return {
            "channel": input["channel"],
            "ts": input["ts"],
            "emoji": match["name"],
            "users": match.get("users") or [],
        }

    async def await_reply(self, input: t.AwaitReplyInput) -> t.ReplyResult:
        raw = await self._call(
            "conversations.replies", {"channel": input["channel"], "ts": input["threadTs"]}
        )
        reply = next(
            (m for m in raw.get("messages") or [] if m.get("ts") != input["threadTs"]), None
        )
        if reply is None:
            raise RuntimeError(f"No reply yet on thread {input['channel']}/{input['threadTs']}")
        return {
            "channel": input["channel"],
            "threadTs": input["threadTs"],
            "ts": reply.get("ts") or "",
            "text": reply.get("text") or "",
            "user": reply.get("user") or "",
        }

    async def add_reaction(self, input: t.AddReactionInput) -> t.AddReactionResult:
        await self._call(
            "reactions.add",
            {"channel": input["channel"], "timestamp": input["ts"], "name": input["emoji"]},
        )
        return {"ok": True}

    async def schedule_message(self, input: t.ScheduleMessageInput) -> t.ScheduleMessageResult:
        raw = await self._call(
            "chat.scheduleMessage",
            {"channel": input["channel"], "text": input["text"], "post_at": input["postAt"]},
        )
        return {
            "scheduledMessageId": raw["scheduled_message_id"],
            "channel": raw["channel"],
            "postAt": raw["post_at"],
        }

    async def list_channel_history(
        self, input: t.ListChannelHistoryInput
    ) -> list[t.ChannelMessage]:
        raw = await self._call(
            "conversations.history",
            {
                "channel": input["channel"],
                **({"limit": input["limit"]} if input.get("limit") else {}),
            },
        )
        return [
            {"ts": m.get("ts") or "", "text": m.get("text") or "", "user": m.get("user") or ""}
            for m in raw.get("messages") or []
        ]

    async def get_permalink(self, input: t.GetPermalinkInput) -> t.PermalinkResult:
        raw = await self._call(
            "chat.getPermalink", {"channel": input["channel"], "message_ts": input["ts"]}
        )
        return {"permalink": raw["permalink"]}

    async def upload_file(self, input: t.UploadFileInput) -> t.UploadFileResult:
        content = input["content"].encode("utf-8")
        ticket = await self._call(
            "files.getUploadURLExternal",
            {"filename": input["filename"], "length": len(content)},
            form=True,
        )
        file_id = ticket.get("file_id")
        url = ticket.get("upload_url")
        if not file_id or not url or not url.startswith("https://"):
            raise RuntimeError("Slack API returned incomplete upload details")
        # The URL is signed. Keep the bot token off the byte transfer.
        upload = await self.http.post(
            url, content=content, headers={"Content-Type": "application/octet-stream"}
        )
        if not upload.is_success:
            raise RuntimeError(f"Slack file upload HTTP {upload.status_code}")
        item = {"id": file_id}
        if input.get("title"):
            item["title"] = input["title"]
        body: dict[str, Any] = {"channel_id": input["channel"], "files": [item]}
        if input.get("threadTs"):
            body["thread_ts"] = input["threadTs"]
        raw = await self._call("files.completeUploadExternal", body)
        files = raw.get("files")
        if not files or files[0].get("id") != file_id:
            raise RuntimeError("Slack did not confirm the uploaded file")
        file = files[0]
        result: t.UploadFileResult = {"fileId": file_id}
        if "permalink" in file:
            result["permalink"] = file["permalink"]
        return result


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


def require_web(deps: SlackDeps) -> SlackWebPort:
    if deps.web is None:
        raise ValueError(
            "Slack Web API port is not configured. Set SLACK_BOT_TOKEN (or inject deps.web)."
        )
    return deps.web
