"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict


class ConversationPart(TypedDict):
    author: str
    body: str


class Conversation(TypedDict):
    id: str
    state: str
    contactId: str | None
    parts: list[ConversationPart]


class GetConversationInput(TypedDict):
    conversationId: str


class ReplyInput(TypedDict):
    conversationId: str
    body: str
    type: NotRequired[Literal["comment"] | Literal["note"]]


class ReplyResult(TypedDict):
    conversationId: str
    partId: str


class TagUserInput(TypedDict):
    contactId: str
    tag: str


class TagUserResult(TypedDict):
    contactId: str
    tag: str


class CreateTicketInput(TypedDict):
    title: str
    description: str
    contactId: NotRequired[str]


class CreateTicketResult(TypedDict):
    ticketId: str


class Contact(TypedDict):
    id: str
    email: str | None
    name: str | None
    role: str


class SearchConversationsInput(TypedDict):
    field: str
    operator: str
    value: str


class AssignConversationInput(TypedDict):
    conversationId: str
    adminId: str
    assigneeId: str


class CloseConversationInput(TypedDict):
    conversationId: str
    adminId: str


class GetContactInput(TypedDict):
    contactId: str


class UpdateContactInput(TypedDict):
    contactId: str
    email: NotRequired[str]
    name: NotRequired[str]
    phone: NotRequired[str]
    role: NotRequired[str]
    customAttributes: NotRequired[dict[str, Any]]


class AddNoteInput(TypedDict):
    conversationId: str
    adminId: str
    body: str


class AddNoteResult(TypedDict):
    conversationId: str
    partId: str
