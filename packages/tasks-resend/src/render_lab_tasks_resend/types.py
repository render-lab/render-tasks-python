"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, Never, NotRequired, TypedDict

VerifyWebhookInputHeaders = TypedDict(
    "VerifyWebhookInputHeaders", {"svix-id": str, "svix-timestamp": str, "svix-signature": str}
)

SendInput = TypedDict(
    "SendInput",
    {
        "to": str | list[str],
        "from": str,
        "subject": str,
        "text": NotRequired[str],
        "html": NotRequired[str],
        "replyTo": NotRequired[str],
        "headers": NotRequired[dict[str, str]],
    },
)


class SendResult(TypedDict):
    id: str | None
    delivered: bool


class TemplateInput(TypedDict):
    subject: str
    body: str
    data: NotRequired[dict[str, str | float | bool]]


class TemplateResult(TypedDict):
    subject: str
    text: str
    html: str


class AwaitReplyInput(TypedDict):
    toAddress: str
    correlationId: str
    sinceISO: NotRequired[str]


ReplyDTO = TypedDict("ReplyDTO", {"from": str, "text": str, "receivedAt": str})

AwaitReplyResult = TypedDict(
    "AwaitReplyResult", {"replied": Literal[True], "from": str, "text": str, "receivedAt": str}
)


class SendBatchInput(TypedDict):
    messages: list[SendInput]


class SendBatchResult(TypedDict):
    ids: list[str]


CreateBroadcastInput = TypedDict(
    "CreateBroadcastInput",
    {
        "audienceId": str,
        "from": str,
        "subject": str,
        "html": NotRequired[str],
        "text": NotRequired[str],
        "name": NotRequired[str],
        "replyTo": NotRequired[str],
    },
)


class BroadcastResult(TypedDict):
    id: str


class SendBroadcastInput(TypedDict):
    id: str
    scheduledAt: NotRequired[str]


class AddContactInput(TypedDict):
    audienceId: str
    email: str
    firstName: NotRequired[str]
    lastName: NotRequired[str]
    unsubscribed: NotRequired[bool]


class ContactResult(TypedDict):
    id: str


type ListAudiencesInput = dict[str, Never]


class AudienceDTO(TypedDict):
    id: str
    name: str


class DeliveryStatusInput(TypedDict):
    id: str


class DeliveryStatusResult(TypedDict):
    id: str
    status: str
    lastEvent: NotRequired[str]


class VerifyWebhookInput(TypedDict):
    payload: str
    headers: VerifyWebhookInputHeaders
    secret: NotRequired[str]


class VerifyWebhookResult(TypedDict):
    id: str
    type: str
    verified: Literal[True]
    data: Any
