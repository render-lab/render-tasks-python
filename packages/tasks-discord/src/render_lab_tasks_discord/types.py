"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type Json = str | float | bool | None | list[Json] | dict[str, Json]


class PostMessageInput(TypedDict):
    channelId: str
    content: str
    components: NotRequired[list[Json]]


class MessageRef(TypedDict):
    messageId: str
    channelId: str


class CreateThreadInput(TypedDict):
    channelId: str
    name: str
    messageId: NotRequired[str]


class ThreadRef(TypedDict):
    threadId: str


class AwaitButtonInput(TypedDict):
    messageId: str
    customId: NotRequired[str]


class AwaitButtonResult(TypedDict):
    clicked: Literal[True]
    userId: str
    customId: str


class EditMessageInput(TypedDict):
    channelId: str
    messageId: str
    content: str
    components: NotRequired[list[Json]]


class EditMessageResult(TypedDict):
    id: str


class AddReactionInput(TypedDict):
    channelId: str
    messageId: str
    emoji: str


class AddReactionResult(TypedDict):
    ok: Literal[True]


class AwaitReactionInput(TypedDict):
    channelId: str
    messageId: str
    emoji: str
    userId: NotRequired[str]


class AwaitReactionResult(TypedDict):
    reacted: Literal[True]
    userId: str


class CreateWebhookMessageInput(TypedDict):
    webhookUrl: str
    content: str
    username: NotRequired[str]


class CreateWebhookMessageResult(TypedDict):
    ok: Literal[True]


class ListMessagesInput(TypedDict):
    channelId: str
    limit: NotRequired[float]


class DiscordMessage(TypedDict):
    id: str
    authorId: str
    content: str
    timestamp: str
