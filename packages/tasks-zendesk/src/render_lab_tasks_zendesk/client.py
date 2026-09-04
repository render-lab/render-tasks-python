"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import os
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol, TypedDict, cast

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    loads_json,
    nullish,
    pick,
    query,
    required,
)

from . import types as t


class ZendeskUpdateConflictError(RuntimeError):
    def __init__(self, ticket_id: float) -> None:
        self.ticketId = ticket_id
        super().__init__(
            f"Zendesk ticket {js_string(ticket_id)} update conflicted "
            f"(HTTP 409): the ticket changed since the supplied "
            f"updatedAt. Re-fetch the ticket and decide whether to "
            f"replay the update."
        )


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def number(value: Any) -> Any:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def page_size(input: Mapping[str, Any], label: str) -> float:
    n = input.get("pageSize", 100)
    if (
        isinstance(n, bool)
        or not isinstance(n, (int, float))
        or not math.isfinite(n)
        or not 1 <= n <= 100
        or int(n) != n
    ):
        raise ValueError(
            f"{label} pageSize must be an integer between 1 and 100, received {js_string(n)}."
        )
    return n


def budget(value: Any, label: str) -> None:
    n = len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
    if n > 3_500_000:
        raise ValueError(
            f"Zendesk {label} page is {n} bytes, exceeding the 3500000-byte limit. Lower pageSize."
        )


def update_fields(patch: Mapping[str, Any], updated: str, id: float) -> dict[str, Any]:
    if not isinstance(updated, str) or not updated:
        raise ValueError(
            f"Zendesk update for ticket {js_string(id)} requires "
            f"updatedAt for safe (optimistic) updates."
        )
    fields = {
        v: patch[k]
        for k, v in {
            "status": "status",
            "priority": "priority",
            "assigneeId": "assignee_id",
            "tags": "tags",
            "customFields": "custom_fields",
        }.items()
        if k in patch
    }
    if "custom_fields" in fields:
        fields["custom_fields"] = [pick(v, "id", "value") for v in fields["custom_fields"]]
    if not fields:
        raise ValueError(
            f"Zendesk update for ticket {js_string(id)} has an empty patch; nothing to change."
        )
    return {**fields, "safe_update": True, "updated_stamp": updated}


def ticket(value: Any) -> t.ZendeskTicket:
    row = obj(value)
    return cast(
        t.ZendeskTicket,
        {
            **pick(row, "id", "status"),
            "subject": nullish(row.get("subject"), ""),
            "description": nullish(row.get("description"), ""),
            "priority": row.get("priority"),
            "requesterId": row.get("requester_id"),
            "assigneeId": row.get("assignee_id"),
            "organizationId": row.get("organization_id"),
            "tags": array(row.get("tags")),
            "createdAt": nullish(row.get("created_at"), ""),
            "updatedAt": nullish(row.get("updated_at"), ""),
            "customFields": [
                {**pick(obj(v), "id"), "value": obj(v).get("value")}
                for v in array(row.get("custom_fields"))
            ],
        },
    )


def comment(value: Any) -> t.ZendeskComment:
    row = obj(value)
    result = {
        **pick(row, "id"),
        "body": nullish(row.get("body"), ""),
        "public": nullish(row.get("public"), True),
        "createdAt": nullish(row.get("created_at"), ""),
    }
    if "author_id" in row:
        result["authorId"] = row["author_id"]
    return cast(t.ZendeskComment, result)


def job_ref(value: Any) -> t.ZendeskJobRef:
    row = obj(value)
    return cast(
        t.ZendeskJobRef, {"id": js_string(nullish(row.get("id"), "")), **pick(row, "status")}
    )


class PageMeta(TypedDict):
    nextCursor: str | None
    hasMore: bool


def page_meta(row: Mapping[str, Any]) -> PageMeta:
    meta = obj(row.get("meta"))
    more = bool(meta.get("has_more"))
    return {"nextCursor": meta.get("after_cursor") if more else None, "hasMore": more}


def verify_signature(
    secret: str,
    timestamp: str,
    raw_body: str,
    signature: str,
    max_age_seconds: float,
    now: datetime,
) -> bool:
    if not timestamp or not signature:
        return False
    try:
        signed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if signed.tzinfo is None:
            signed = signed.replace(tzinfo=UTC)
        if abs((now - signed).total_seconds()) > max_age_seconds:
            return False
    except (ValueError, OverflowError):
        return False
    expected = base64.b64encode(
        hmac.new(secret.encode(), (timestamp + raw_body).encode(), hashlib.sha256).digest()
    )
    return hmac.compare_digest(expected, signature.encode())


class Port(Protocol):
    async def await_job(self, input: t.AwaitJobInput) -> t.ZendeskJob: ...
    async def create_ticket(self, input: t.CreateTicketInput) -> t.CreateTicketResult: ...
    async def get_job_status(self, input: t.GetJobStatusInput) -> t.ZendeskJob: ...
    async def get_ticket(self, input: t.GetTicketInput) -> t.ZendeskTicket: ...
    async def incremental_export_tickets(
        self, input: t.IncrementalExportTicketsInput
    ) -> t.IncrementalTicketPage: ...
    async def list_ticket_comments(self, input: t.ListTicketCommentsInput) -> t.CommentPage: ...
    async def reply_to_ticket(self, input: t.ReplyToTicketInput) -> t.ReplyToTicketResult: ...
    async def search_tickets(self, input: t.SearchTicketsInput) -> t.TicketPage: ...
    async def start_bulk_update(self, input: t.StartBulkUpdateInput) -> t.ZendeskJobRef: ...
    async def update_ticket(self, input: t.UpdateTicketInput) -> t.UpdateTicketResult: ...
    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult: ...


@dataclass(frozen=True)
class Deps:
    zendesk: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            lambda: "https://" + required(self.env, "ZENDESK_SUBDOMAIN") + ".zendesk.com/api/v2",
            auth=self._auth,
            label="Zendesk API",
        )
        self.now: Callable[[], datetime] = lambda: datetime.now(UTC)

    def _auth(self) -> dict[str, str]:
        if self.env.get("ZENDESK_OAUTH_TOKEN"):
            return {"authorization": "Bearer " + self.env["ZENDESK_OAUTH_TOKEN"]}
        if self.env.get("ZENDESK_EMAIL") and self.env.get("ZENDESK_API_TOKEN"):
            token = base64.b64encode(
                (self.env["ZENDESK_EMAIL"] + "/token:" + self.env["ZENDESK_API_TOKEN"]).encode()
            ).decode()
            return {"authorization": "Basic " + token}
        raise ValueError(
            "ZENDESK_OAUTH_TOKEN (or both ZENDESK_EMAIL and "
            "ZENDESK_API_TOKEN) is required for the zendesk.* tasks."
        )

    async def _call(self, path: str, method: str = "GET", body: Any = None) -> dict[str, Any]:
        text = await self.api.call(
            path,
            method=method,
            response_type="text",
            **({"body": body} if body is not None else {}),
        )
        return obj(loads_json(text))

    async def get_ticket(self, input: t.GetTicketInput) -> t.ZendeskTicket:
        return ticket(
            (await self._call("/tickets/" + enc(input["ticketId"]) + ".json")).get("ticket")
        )

    async def search_tickets(self, input: t.SearchTicketsInput) -> t.TicketPage:
        params = {"query": input["query"], "page[size]": page_size(input, "searchTickets")}
        if input.get("afterCursor"):
            params["page[after]"] = input["afterCursor"]
        row = await self._call("/search.json?" + query(params))
        tickets = [ticket(v) for v in array(row.get("results"))]
        budget(tickets, "search")
        return {"tickets": tickets, **page_meta(row)}

    async def create_ticket(self, input: t.CreateTicketInput) -> t.CreateTicketResult:
        body: dict[str, Any] = {
            "subject": input["subject"],
            "comment": {
                "body": input["comment"]["body"],
                "public": input["comment"].get("public", True),
            },
            **pick(input, "priority", "tags"),
        }
        if "requester" in input:
            body["requester"] = pick(input["requester"], "email", "name")
        if "customFields" in input:
            body["custom_fields"] = [pick(v, "id", "value") for v in input["customFields"]]
        row = await self._call("/tickets.json", "POST", {"ticket": body})
        return {"ticket": ticket(row.get("ticket"))}

    async def update_ticket(self, input: t.UpdateTicketInput) -> t.UpdateTicketResult:
        fields = update_fields(input["patch"], input["updatedAt"], input["ticketId"])
        try:
            row = await self._call(
                "/tickets/" + enc(input["ticketId"]) + ".json", "PUT", {"ticket": fields}
            )
        except ApiError as error:
            if error.status == 409:
                raise ZendeskUpdateConflictError(input["ticketId"]) from error
            raise
        return {"ticket": ticket(row.get("ticket"))}

    async def reply_to_ticket(self, input: t.ReplyToTicketInput) -> t.ReplyToTicketResult:
        comment: dict[str, Any] = {"body": input["body"], "public": input.get("public", True)}
        if "authorId" in input:
            comment["author_id"] = input["authorId"]
        row = await self._call(
            "/tickets/" + enc(input["ticketId"]) + ".json", "PUT", {"ticket": {"comment": comment}}
        )
        return {"ticket": ticket(row.get("ticket"))}

    async def list_ticket_comments(self, input: t.ListTicketCommentsInput) -> t.CommentPage:
        params: dict[str, Any] = {"page[size]": page_size(input, "listTicketComments")}
        if input.get("afterCursor"):
            params["page[after]"] = input["afterCursor"]
        row = await self._call(
            "/tickets/" + enc(input["ticketId"]) + "/comments.json?" + query(params)
        )
        comments = [comment(v) for v in array(row.get("comments"))]
        budget(comments, "comments")
        return {"comments": comments, **page_meta(row)}

    async def start_bulk_update(self, input: t.StartBulkUpdateInput) -> t.ZendeskJobRef:
        rows = input["tickets"]
        if not rows:
            raise ValueError("startBulkUpdate requires at least one ticket.")
        if len(rows) > 100:
            raise ValueError(
                f"Zendesk bulk update is limited to 100 tickets per job, received {len(rows)}."
            )
        tickets = [
            {"id": r["id"], **update_fields(r["patch"], r["updatedAt"], r["id"])} for r in rows
        ]
        row = await self._call("/tickets/update_many.json", "PUT", {"tickets": tickets})
        return job_ref(row.get("job_status"))

    async def get_job_status(self, input: t.GetJobStatusInput) -> t.ZendeskJob:
        row = obj(
            (await self._call("/job_statuses/" + enc(input["jobId"]) + ".json")).get("job_status")
        )
        return {
            **job_ref(row),
            "total": number(row.get("total")),
            "progress": number(row.get("progress")),
            "results": array(row.get("results")),
            "message": row.get("message"),
        }

    async def await_job(self, input: t.AwaitJobInput) -> t.ZendeskJob:
        job = await self.get_job_status(input)
        status = job["status"]
        id = input["jobId"]
        if status == "completed":
            return job
        if status in ("queued", "working"):
            raise RuntimeError(
                f"Zendesk job {id} is still {status} "
                f"({js_string(job['progress'])}/{js_string(job['total'])})."
            )
        if status in ("failed", "killed"):
            detail = ": " + job["message"] if job["message"] else ""
            raise RuntimeError(f"Zendesk job {id} ended with status {status}{detail}.")
        raise RuntimeError(f"Unknown Zendesk job status: {status}")

    async def incremental_export_tickets(
        self, input: t.IncrementalExportTicketsInput
    ) -> t.IncrementalTicketPage:
        params = (
            {"cursor": input["cursor"]} if "cursor" in input else {"start_time": input["startTime"]}
        )
        row = await self._call("/incremental/tickets/cursor.json?" + query(params))
        tickets = [ticket(v) for v in array(row.get("tickets"))]
        budget(tickets, "incremental export")
        return {
            "tickets": tickets,
            "nextCursor": nullish(row.get("after_cursor"), ""),
            "endOfStream": bool(row.get("end_of_stream")),
        }

    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult:
        secret = required(self.env, "ZENDESK_WEBHOOK_SECRET")
        return {
            "valid": verify_signature(
                secret,
                input["timestamp"],
                input["rawBody"],
                input["signature"],
                input.get("maxAgeSeconds", 300),
                self.now(),
            )
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(zendesk=Client(http))


ZendeskPort = Port
ZendeskClient = Client
ZendeskDeps = Deps
