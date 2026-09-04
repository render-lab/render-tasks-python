"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, nullish, pick, required

from . import types as t


def to_conversation(data: Any, fallback: str = "") -> dict[str, Any]:
    data = data or {}
    parts = []
    for part in nullish((data.get("conversation_parts") or {}).get("conversation_parts"), []):
        if part is None or nullish(part.get("body"), "") == "":
            continue
        author = part.get("author") or {}
        parts.append(
            {
                "author": author.get("name") or author.get("type") or author.get("id") or "unknown",
                "body": nullish(part.get("body"), ""),
            }
        )
    contacts = nullish((data.get("contacts") or {}).get("contacts"), [])
    return {
        "id": str(nullish(data.get("id"), fallback)),
        "state": nullish(data.get("state"), "unknown"),
        "contactId": contacts[0].get("id") if contacts else None,
        "parts": parts,
    }


def to_contact(data: Any, fallback: str = "") -> dict[str, Any]:
    data = data or {}
    return {
        "id": str(nullish(data.get("id"), fallback)),
        "email": data.get("email"),
        "name": data.get("name"),
        "role": nullish(data.get("role"), "unknown"),
    }


def part_id(data: Any) -> str:
    data = data or {}
    parts = nullish((data.get("conversation_parts") or {}).get("conversation_parts"), [])
    return str(nullish(parts[-1].get("id") if parts else None, nullish(data.get("id"), "")))


class Port(Protocol):
    async def add_note(self, input: t.AddNoteInput) -> t.AddNoteResult: ...
    async def assign_conversation(self, input: t.AssignConversationInput) -> t.Conversation: ...
    async def close_conversation(self, input: t.CloseConversationInput) -> t.Conversation: ...
    async def create_ticket(self, input: t.CreateTicketInput) -> t.CreateTicketResult: ...
    async def get_contact(self, input: t.GetContactInput) -> t.Contact: ...
    async def get_conversation(self, input: t.GetConversationInput) -> t.Conversation: ...
    async def reply(self, input: t.ReplyInput) -> t.ReplyResult: ...
    async def search_conversations(
        self, input: t.SearchConversationsInput
    ) -> list[t.Conversation]: ...
    async def tag_user(self, input: t.TagUserInput) -> t.TagUserResult: ...
    async def update_contact(self, input: t.UpdateContactInput) -> t.Contact: ...


@dataclass(frozen=True)
class Deps:
    intercom: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://api.intercom.io",
            auth=lambda: {
                "authorization": "Bearer " + required(self.env, "INTERCOM_ACCESS_TOKEN"),
                "accept": "application/json",
            },
            label="Intercom API",
        )

    async def get_conversation(self, input: t.GetConversationInput) -> Any:
        return to_conversation(
            await self.http.call(f"/conversations/{input['conversationId']}"),
            input["conversationId"],
        )

    async def reply(self, input: t.ReplyInput) -> Any:
        data = await self.http.call(
            f"/conversations/{input['conversationId']}/reply",
            method="POST",
            body={
                "message_type": nullish(input.get("type"), "comment"),
                "type": "admin",
                "body": input["body"],
            },
        )
        return {"conversationId": input["conversationId"], "partId": part_id(data)}

    async def tag_user(self, input: t.TagUserInput) -> Any:
        await self.http.call(
            f"/contacts/{input['contactId']}/tags", method="POST", body={"id": input["tag"]}
        )
        return pick(input, "contactId", "tag")

    async def create_ticket(self, input: t.CreateTicketInput) -> Any:
        attrs = {"_default_title_": input["title"]}
        if "description" in input:
            attrs["_default_description_"] = input["description"]
        body: dict[str, Any] = {"ticket_attributes": attrs}
        if input.get("contactId"):
            body["contacts"] = [{"id": input["contactId"]}]
        data = await self.http.call("/tickets", method="POST", body=body)
        return {"ticketId": str(nullish((data or {}).get("id"), ""))}

    async def search_conversations(self, input: t.SearchConversationsInput) -> Any:
        data = await self.http.call(
            "/conversations/search",
            method="POST",
            body={"query": pick(input, "field", "operator", "value")},
        )
        return [to_conversation(c) for c in nullish((data or {}).get("conversations"), [])]

    async def assign_conversation(self, input: t.AssignConversationInput) -> Any:
        data = await self.http.call(
            f"/conversations/{input['conversationId']}/parts",
            method="POST",
            body={
                "message_type": "assignment",
                "type": "admin",
                "admin_id": input["adminId"],
                "assignee_id": input["assigneeId"],
            },
        )
        return to_conversation(data, input["conversationId"])

    async def close_conversation(self, input: t.CloseConversationInput) -> Any:
        data = await self.http.call(
            f"/conversations/{input['conversationId']}/parts",
            method="POST",
            body={"message_type": "close", "type": "admin", "admin_id": input["adminId"]},
        )
        return to_conversation(data, input["conversationId"])

    async def get_contact(self, input: t.GetContactInput) -> Any:
        return to_contact(
            await self.http.call(f"/contacts/{input['contactId']}"), input["contactId"]
        )

    async def update_contact(self, input: t.UpdateContactInput) -> Any:
        body = pick(input, "email", "name", "phone", "role")
        if "customAttributes" in input:
            body["custom_attributes"] = input["customAttributes"]
        return to_contact(
            await self.http.call(f"/contacts/{input['contactId']}", method="PUT", body=body),
            input["contactId"],
        )

    async def add_note(self, input: t.AddNoteInput) -> Any:
        data = await self.http.call(
            f"/conversations/{input['conversationId']}/parts",
            method="POST",
            body={
                "message_type": "note",
                "type": "admin",
                "admin_id": input["adminId"],
                "body": input["body"],
            },
        )
        return {"conversationId": input["conversationId"], "partId": part_id(data)}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(intercom=Client(http))


IntercomPort = Port
IntercomClient = Client
IntercomDeps = Deps
