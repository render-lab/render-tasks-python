"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type MessageStatus = (
    Literal["accepted"]
    | Literal["scheduled"]
    | Literal["queued"]
    | Literal["sending"]
    | Literal["sent"]
    | Literal["delivered"]
    | Literal["read"]
    | Literal["undelivered"]
    | Literal["failed"]
    | Literal["canceled"]
    | Literal["receiving"]
    | Literal["received"]
)

TwilioMessage = TypedDict(
    "TwilioMessage",
    {
        "sid": str,
        "from": str,
        "to": str,
        "body": str,
        "status": MessageStatus,
        "direction": str,
        "errorCode": float | None,
        "errorMessage": str | None,
        "dateCreated": str | None,
        "dateUpdated": str | None,
        "dateSent": str | None,
        "numSegments": str,
        "price": str | None,
        "priceUnit": str | None,
    },
)

SendMessageInput = TypedDict(
    "SendMessageInput",
    {
        "to": str,
        "body": str,
        "from": NotRequired[str],
        "messagingServiceSid": NotRequired[str],
        "mediaUrls": NotRequired[list[str]],
        "statusCallback": NotRequired[str],
        "sendAt": NotRequired[str],
    },
)


class GetMessageInput(TypedDict):
    messageSid: str


ListMessagesInput = TypedDict(
    "ListMessagesInput",
    {
        "to": NotRequired[str],
        "from": NotRequired[str],
        "dateSentAfter": NotRequired[str],
        "dateSentBefore": NotRequired[str],
        "pageSize": NotRequired[float],
        "pageToken": NotRequired[str],
    },
)


class MessagePage(TypedDict):
    messages: list[TwilioMessage]
    nextPageToken: str | None


class AwaitMessageDeliveryInput(TypedDict):
    messageSid: str
    target: Literal["sent"] | Literal["delivered"] | Literal["read"]


class CancelScheduledMessageInput(TypedDict):
    messageSid: str


class CancelScheduledMessageResult(TypedDict):
    message: TwilioMessage
    canceled: Literal[True]


class ReplyToConversationInput(TypedDict):
    conversationSid: str
    author: str
    body: str
    serviceSid: NotRequired[str]


class ConversationMessage(TypedDict):
    sid: str
    conversationSid: str
    author: str
    body: str
    index: float
    createdAt: str | None


class ListConversationMessagesInput(TypedDict):
    conversationSid: str
    serviceSid: NotRequired[str]
    order: NotRequired[Literal["asc"] | Literal["desc"]]
    pageSize: NotRequired[float]
    pageToken: NotRequired[str]


class ConversationMessagePage(TypedDict):
    messages: list[ConversationMessage]
    nextPageToken: str | None


class StartVerificationInput(TypedDict):
    to: str
    channel: Literal["sms"] | Literal["call"] | Literal["whatsapp"] | Literal["email"]
    serviceSid: NotRequired[str]
    locale: NotRequired[str]
    customFriendlyName: NotRequired[str]


class Verification(TypedDict):
    sid: str
    to: str
    channel: str
    status: Literal["pending"] | Literal["approved"] | Literal["canceled"]
    valid: bool


class CheckVerificationInput(TypedDict):
    to: str
    code: str
    serviceSid: NotRequired[str]


class VerifyWebhookInput(TypedDict):
    url: str
    signature: str
    rawBody: str
    contentType: Literal["application/json"] | Literal["application/x-www-form-urlencoded"]


class VerifyWebhookResult(TypedDict):
    valid: bool
