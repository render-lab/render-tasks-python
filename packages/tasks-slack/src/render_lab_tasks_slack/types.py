from typing import Literal, NotRequired, TypedDict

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
    # Set false to suppress Slack's preview cards for links in the message.
    unfurlLinks: NotRequired[bool]
    # Set false to suppress Slack's inline images and video for media links.
    unfurlMedia: NotRequired[bool]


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
    unfurlLinks: NotRequired[bool]
    unfurlMedia: NotRequired[bool]


class WebMessageInput(TypedDict):
    channel: str
    text: str
    blocks: NotRequired[list[SlackBlock]]
    unfurlLinks: NotRequired[bool]
    unfurlMedia: NotRequired[bool]


class ThreadRef(TypedDict):
    channel: str
    ts: str


class OpenThreadInput(TypedDict):
    channel: str
    text: str


class UpdateMessageInput(TypedDict):
    channel: str
    ts: str
    text: str
    blocks: NotRequired[list[SlackBlock]]


class AwaitReactionInput(TypedDict):
    channel: str
    ts: str
    emoji: NotRequired[str]


class ReactionResult(TypedDict):
    channel: str
    ts: str
    emoji: str
    users: list[str]


class UploadFileInput(TypedDict):
    channel: str
    filename: str
    content: str
    title: NotRequired[str]
    threadTs: NotRequired[str]


class UploadFileResult(TypedDict):
    fileId: str
    permalink: NotRequired[str]


class AwaitReplyInput(TypedDict):
    channel: str
    threadTs: str


class ReplyResult(TypedDict):
    channel: str
    threadTs: str
    user: str
    text: str
    ts: str


class AddReactionInput(TypedDict):
    channel: str
    ts: str
    emoji: str


class AddReactionResult(TypedDict):
    ok: Literal[True]


class ScheduleMessageInput(TypedDict):
    channel: str
    text: str
    postAt: float


class ScheduleMessageResult(TypedDict):
    scheduledMessageId: str
    channel: str
    postAt: float


class ListChannelHistoryInput(TypedDict):
    channel: str
    limit: NotRequired[float]


class ChannelMessage(TypedDict):
    ts: str
    user: str
    text: str


class GetPermalinkInput(TypedDict):
    channel: str
    ts: str


class PermalinkResult(TypedDict):
    permalink: str
