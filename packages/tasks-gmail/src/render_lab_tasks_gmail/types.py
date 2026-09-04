"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Never, NotRequired, TypedDict

GmailMessage = TypedDict(
    "GmailMessage",
    {"id": str, "threadId": str, "from": str, "subject": str, "snippet": str, "date": str},
)


class SearchInput(TypedDict):
    query: str
    limit: NotRequired[float]


class DraftInput(TypedDict):
    to: str
    subject: str
    body: str


class DraftResult(TypedDict):
    draftId: str


class SendInput(TypedDict):
    to: str
    subject: str
    body: str


class SendResult(TypedDict):
    messageId: str


class LabelInput(TypedDict):
    messageId: str
    addLabels: NotRequired[list[str]]
    removeLabels: NotRequired[list[str]]


class LabelResult(TypedDict):
    messageId: str


class GmailFullMessage(GmailMessage):
    to: str
    body: str


class GetMessageInput(TypedDict):
    id: str


class GetThreadInput(TypedDict):
    id: str


class GmailThread(TypedDict):
    id: str
    messages: list[GmailMessage]


class ReplyInput(TypedDict):
    messageId: str
    body: str


class ForwardInput(TypedDict):
    messageId: str
    to: str
    note: NotRequired[str]


class ThreadReplyResult(TypedDict):
    messageId: str
    threadId: str


class CreateLabelInput(TypedDict):
    name: str


class CreateLabelResult(TypedDict):
    id: str
    name: str


class ArchiveInput(TypedDict):
    messageId: str


class ArchiveResult(TypedDict):
    messageId: str


class TrashInput(TypedDict):
    messageId: str


class TrashResult(TypedDict):
    messageId: str


class AwaitReplyInput(TypedDict):
    threadId: NotRequired[str]
    query: NotRequired[str]
    afterEpoch: NotRequired[float]


DraftReplyInput = TypedDict(
    "DraftReplyInput",
    {"threadId": str, "body": str, "messageId": NotRequired[str], "from": NotRequired[str]},
)


class DraftReplyResult(TypedDict):
    draftId: str
    threadId: str
    messageId: NotRequired[str]


class GmailLabel(TypedDict):
    id: str
    name: str


class ListLabelsResult(TypedDict):
    labels: list[GmailLabel]


class LabelThreadInput(TypedDict):
    threadId: str
    addLabels: NotRequired[list[str]]
    removeLabels: NotRequired[list[str]]


class LabelThreadResult(TypedDict):
    threadId: str


class GetFullThreadInput(TypedDict):
    id: str
    maxMessages: NotRequired[float]
    maxBodyChars: NotRequired[float]


class GmailFullThread(TypedDict):
    id: str
    messages: list[GmailFullMessage]
    truncated: bool


type ListLabelsInput = dict[str, Never]
