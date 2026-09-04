"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, enc, js_string, nullish, pick, required

from . import types as t


class InteractionPort(Protocol):
    async def find_click(
        self, message_id: str, custom_id: str | None = None
    ) -> dict[str, str] | None: ...


class Port(Protocol):
    async def add_reaction(self, input: t.AddReactionInput) -> t.AddReactionResult: ...
    async def await_reaction(self, input: t.AwaitReactionInput) -> t.AwaitReactionResult: ...
    async def create_thread(self, input: t.CreateThreadInput) -> t.ThreadRef: ...
    async def create_webhook_message(
        self, input: t.CreateWebhookMessageInput
    ) -> t.CreateWebhookMessageResult: ...
    async def edit_message(self, input: t.EditMessageInput) -> t.EditMessageResult: ...
    async def list_messages(self, input: t.ListMessagesInput) -> list[t.DiscordMessage]: ...
    async def post_message(self, input: t.PostMessageInput) -> t.MessageRef: ...


@dataclass(frozen=True)
class Deps:
    discord: Port
    interactions: InteractionPort | None = None


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://discord.com/api/v10",
            auth=lambda: {"authorization": "Bot " + required(self.env, "DISCORD_BOT_TOKEN")},
            label="Discord API",
        )
        self.webhook = HttpClient(http, "", label="Discord webhook")

    async def post_message(self, input: t.PostMessageInput) -> Any:
        body = pick(input, "content")
        if input.get("components") is not None:
            body["components"] = input["components"]
        data = await self.http.call(
            f"/channels/{input['channelId']}/messages", method="POST", body=body
        )
        return {"messageId": data["id"], "channelId": input["channelId"]}

    async def edit_message(self, input: t.EditMessageInput) -> Any:
        body = pick(input, "content")
        if input.get("components") is not None:
            body["components"] = input["components"]
        data = await self.http.call(
            f"/channels/{input['channelId']}/messages/{input['messageId']}",
            method="PATCH",
            body=body,
        )
        return {"id": data["id"]}

    async def create_thread(self, input: t.CreateThreadInput) -> Any:
        path = f"/channels/{input['channelId']}"
        body: dict[str, Any] = {"name": input["name"]}
        if input.get("messageId"):
            path += f"/messages/{input['messageId']}"
        else:
            body["type"] = 11
        data = await self.http.call(path + "/threads", method="POST", body=body)
        return {"threadId": data["id"]}

    async def add_reaction(self, input: t.AddReactionInput) -> Any:
        await self.http.call(
            f"/channels/{input['channelId']}/messages/{input['messageId']}/reactions/{enc(input['emoji'])}/@me",
            method="PUT",
            response_type="text",
        )
        return {"ok": True}

    async def await_reaction(self, input: t.AwaitReactionInput) -> Any:
        users = await self.http.call(
            f"/channels/{input['channelId']}/messages/{input['messageId']}/reactions/{enc(input['emoji'])}"
        )
        match = next(
            (u for u in users if not input.get("userId") or u["id"] == input["userId"]), None
        )
        if match is None:
            suffix = f" from {input['userId']}" if input.get("userId") else ""
            raise RuntimeError(
                f"awaitReaction: no {input['emoji']} reaction yet on "
                f"{input['channelId']}/{input['messageId']}{suffix}"
            )
        return {"reacted": True, "userId": match["id"]}

    async def create_webhook_message(self, input: t.CreateWebhookMessageInput) -> Any:
        body = pick(input, "content")
        if input.get("username"):
            body["username"] = input["username"]
        await self.webhook.call(input["webhookUrl"], method="POST", body=body, response_type="text")
        return {"ok": True}

    async def list_messages(self, input: t.ListMessagesInput) -> Any:
        limit = js_string(nullish(input.get("limit"), 50))
        data = await self.http.call(f"/channels/{input['channelId']}/messages?limit={limit}")
        return [
            {
                "id": m["id"],
                "authorId": m["author"]["id"],
                "content": m["content"],
                "timestamp": m["timestamp"],
            }
            for m in data
        ]


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(discord=Client(http))


DiscordPort = Port
DiscordClient = Client
DiscordDeps = Deps
