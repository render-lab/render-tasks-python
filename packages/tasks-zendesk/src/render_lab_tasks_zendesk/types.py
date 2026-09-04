"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, Never, NotRequired, TypedDict


class IncrementalExportTicketsInputValueVariant2(TypedDict):
    startTime: NotRequired[Never]
    cursor: str


class IncrementalExportTicketsInputValueVariant1(TypedDict):
    startTime: float
    cursor: NotRequired[Never]


class TicketPatchCustomFieldsItem(TypedDict):
    id: float
    value: Json


class CreateTicketInputCustomFieldsItem(TypedDict):
    id: float
    value: Json


class CreateTicketInputRequester(TypedDict):
    email: str
    name: NotRequired[str]


class CreateTicketInputComment(TypedDict):
    body: str
    public: NotRequired[bool]


class ZendeskTicketCustomFieldsItem(TypedDict):
    id: float
    value: Json


type Json = str | float | bool | None | list[Json] | dict[str, Json]

type JsonObject = dict[str, Json]

type TicketStatus = (
    Literal["new"]
    | Literal["open"]
    | Literal["pending"]
    | Literal["hold"]
    | Literal["solved"]
    | Literal["closed"]
)


class ZendeskTicket(TypedDict):
    id: float
    subject: str
    description: str
    status: TicketStatus
    priority: Literal["urgent"] | Literal["high"] | Literal["normal"] | Literal["low"] | None
    requesterId: float | None
    assigneeId: float | None
    organizationId: float | None
    tags: list[str]
    createdAt: str
    updatedAt: str
    customFields: list[ZendeskTicketCustomFieldsItem]


class ZendeskComment(TypedDict):
    id: float
    authorId: float
    body: str
    public: bool
    createdAt: str


class GetTicketInput(TypedDict):
    ticketId: float


class SearchTicketsInput(TypedDict):
    query: str
    pageSize: NotRequired[float]
    afterCursor: NotRequired[str]


class TicketPage(TypedDict):
    tickets: list[ZendeskTicket]
    nextCursor: str | None
    hasMore: bool


class CreateTicketInput(TypedDict):
    subject: str
    comment: CreateTicketInputComment
    requester: NotRequired[CreateTicketInputRequester]
    priority: NotRequired[Literal["urgent"] | Literal["high"] | Literal["normal"] | Literal["low"]]
    tags: NotRequired[list[str]]
    customFields: NotRequired[list[CreateTicketInputCustomFieldsItem]]


class CreateTicketResult(TypedDict):
    ticket: ZendeskTicket


class TicketPatch(TypedDict):
    status: NotRequired[Literal["new", "open", "pending", "hold", "solved"]]
    priority: NotRequired[
        Literal["urgent"] | Literal["high"] | Literal["normal"] | Literal["low"] | None
    ]
    assigneeId: NotRequired[float | None]
    tags: NotRequired[list[str]]
    customFields: NotRequired[list[TicketPatchCustomFieldsItem]]


class UpdateTicketInput(TypedDict):
    ticketId: float
    updatedAt: str
    patch: TicketPatch


class UpdateTicketResult(TypedDict):
    ticket: ZendeskTicket


class ReplyToTicketInput(TypedDict):
    ticketId: float
    body: str
    public: NotRequired[bool]
    authorId: NotRequired[float]


class ReplyToTicketResult(TypedDict):
    ticket: ZendeskTicket


class ListTicketCommentsInput(TypedDict):
    ticketId: float
    pageSize: NotRequired[float]
    afterCursor: NotRequired[str]


class CommentPage(TypedDict):
    comments: list[ZendeskComment]
    nextCursor: str | None
    hasMore: bool


class BulkTicketUpdate(TypedDict):
    id: float
    updatedAt: str
    patch: TicketPatch


class StartBulkUpdateInput(TypedDict):
    tickets: list[BulkTicketUpdate]


class ZendeskJobRef(TypedDict):
    id: str
    status: (
        Literal["queued"]
        | Literal["working"]
        | Literal["completed"]
        | Literal["failed"]
        | Literal["killed"]
    )


class ZendeskJob(ZendeskJobRef):
    total: float
    progress: float
    results: list[Json]
    message: str | None


class GetJobStatusInput(TypedDict):
    jobId: str


class AwaitJobInput(GetJobStatusInput):
    pass


type IncrementalExportTicketsInput = (
    IncrementalExportTicketsInputValueVariant1 | IncrementalExportTicketsInputValueVariant2
)


class IncrementalTicketPage(TypedDict):
    tickets: list[ZendeskTicket]
    nextCursor: str
    endOfStream: bool


class VerifyWebhookInput(TypedDict):
    rawBody: str
    signature: str
    timestamp: str
    maxAgeSeconds: NotRequired[float]


class VerifyWebhookResult(TypedDict):
    valid: bool
