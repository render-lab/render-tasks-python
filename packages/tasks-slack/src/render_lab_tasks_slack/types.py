from typing import NotRequired, TypedDict

type Json = str | int | float | bool | None | list[Json] | dict[str, Json]
type SlackBlock = dict[str, Json]
type SlackAttachment = dict[str, Json]


class PostMessageInput(TypedDict):
    text: str
    title: NotRequired[str]
    context: NotRequired[list[str]]
    markdown: NotRequired[str]
    blocks: NotRequired[list[SlackBlock]]
    attachments: NotRequired[list[SlackAttachment]]
    channel: NotRequired[str]
    username: NotRequired[str]


class PostMessageResult(TypedDict):
    delivered: bool
    channel: NotRequired[str]
    ts: NotRequired[str]


class WebhookPayload(TypedDict):
    text: str
    blocks: NotRequired[list[SlackBlock]]
    attachments: NotRequired[list[SlackAttachment]]
    username: NotRequired[str]
    channel: NotRequired[str]


class WebMessageInput(TypedDict):
    channel: str
    text: str
    blocks: NotRequired[list[SlackBlock]]


class ThreadRef(TypedDict):
    channel: str
    ts: str
