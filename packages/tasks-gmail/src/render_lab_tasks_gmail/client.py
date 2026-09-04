"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import math
import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.google_auth import GoogleAccessToken
from render_lab_tasks_core.http import HttpClient, enc, nullish, pick, query

from . import types as t


def nonnegative_integer(value: float, name: str) -> int:
    if isinstance(value, bool) or not math.isfinite(value) or value < 0 or int(value) != value:
        raise ValueError(name + " must be a nonnegative integer")
    return int(value)


def header(row: Any, name: str) -> str:
    return next(
        (
            h.get("value", "")
            for h in (row.get("payload") or {}).get("headers", [])
            if h.get("name", "").lower() == name.lower()
        ),
        "",
    )


def message(row: Any) -> t.GmailMessage:
    return {
        "id": nullish(row.get("id"), ""),
        "threadId": nullish(row.get("threadId"), ""),
        "from": header(row, "From"),
        "subject": header(row, "Subject"),
        "snippet": nullish(row.get("snippet"), ""),
        "date": header(row, "Date"),
    }


def body(payload: Any) -> str:
    def find(part: Any, mime: str) -> str | None:
        if part.get("mimeType") == mime and (part.get("body") or {}).get("data"):
            return str(part["body"]["data"])
        for child in part.get("parts", []):
            data = find(child, mime)
            if data is not None:
                return data
        return None

    data = (
        find(payload, "text/plain")
        or find(payload, "text/html")
        or (payload.get("body") or {}).get("data")
        or ""
    )
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", errors="replace")


def raw_message(to: str, subject: str, body: str, extra: Mapping[str, str] | None = None) -> str:
    headers = {"To": to, "Subject": subject, **(extra or {})}
    for name, value in headers.items():
        if any(c in name + value for c in "\r\n"):
            raise ValueError("Email headers must not contain CR or LF")
    lines = ["To: " + to, "Subject: " + subject]
    lines.extend(name + ": " + value for name, value in (extra or {}).items() if value)
    lines.extend(["Content-Type: text/plain; charset=UTF-8", "MIME-Version: 1.0", "", body])
    return base64.urlsafe_b64encode("\r\n".join(lines).encode()).decode().rstrip("=")


def reply_headers(row: Any) -> tuple[str, str, dict[str, str]]:
    subject, id = header(row, "Subject"), header(row, "Message-ID")
    references = " ".join(v for v in [header(row, "References"), id] if v)
    return (
        header(row, "From"),
        subject if re.match("re:", subject, re.I) else "Re: " + subject,
        {"In-Reply-To": id, "References": references},
    )


class Port(Protocol):
    async def archive(self, input: t.ArchiveInput) -> t.ArchiveResult: ...
    async def await_reply(self, input: t.AwaitReplyInput) -> t.GmailMessage: ...
    async def create_label(self, input: t.CreateLabelInput) -> t.CreateLabelResult: ...
    async def draft(self, input: t.DraftInput) -> t.DraftResult: ...
    async def draft_reply(self, input: t.DraftReplyInput) -> t.DraftReplyResult: ...
    async def forward(self, input: t.ForwardInput) -> t.ThreadReplyResult: ...
    async def get_full_thread(self, input: t.GetFullThreadInput) -> t.GmailFullThread: ...
    async def get_message(self, input: t.GetMessageInput) -> t.GmailFullMessage: ...
    async def get_thread(self, input: t.GetThreadInput) -> t.GmailThread: ...
    async def label(self, input: t.LabelInput) -> t.LabelResult: ...
    async def label_thread(self, input: t.LabelThreadInput) -> t.LabelThreadResult: ...
    async def list_labels(self, input: t.ListLabelsInput) -> t.ListLabelsResult: ...
    async def reply(self, input: t.ReplyInput) -> t.ThreadReplyResult: ...
    async def search(self, input: t.SearchInput) -> list[t.GmailMessage]: ...
    async def send(self, input: t.SendInput) -> t.SendResult: ...
    async def trash(self, input: t.TrashInput) -> t.TrashResult: ...


@dataclass(frozen=True)
class Deps:
    gmail: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.auth = GoogleAccessToken(http, self.env)
        self.api = HttpClient(
            http,
            "https://gmail.googleapis.com/gmail/v1/users/me",
            auth=self.auth.headers,
            label="Gmail API",
        )
        self._self_address: str | None = None

    async def _metadata(self, id: str, reply: bool = False) -> Any:
        headers = (
            ["From", "Subject", "Message-ID", "References"]
            if reply
            else ["From", "Subject", "Date"]
        )
        return await self.api.call(
            "/messages/"
            + enc(id)
            + "?format=metadata"
            + "".join("&metadataHeaders=" + enc(h) for h in headers)
        )

    async def search(self, input: t.SearchInput) -> list[t.GmailMessage]:
        limit = int(input.get("limit", 20))
        row = await self.api.call("/messages?" + query({"q": input["query"], "maxResults": limit}))
        ids = [stub["id"] for stub in row.get("messages", []) if stub.get("id")][:limit]
        return [message(await self._metadata(id)) for id in ids]

    async def get_message(self, input: t.GetMessageInput) -> t.GmailFullMessage:
        row = await self.api.call("/messages/" + enc(input["id"]) + "?format=full")
        return {**message(row), "to": header(row, "To"), "body": body(row.get("payload") or {})}

    async def get_thread(self, input: t.GetThreadInput) -> t.GmailThread:
        row = await self.api.call("/threads/" + enc(input["id"]))
        return {
            "id": nullish(row.get("id"), input["id"]),
            "messages": [message(m) for m in row.get("messages", [])],
        }

    async def get_full_thread(self, input: t.GetFullThreadInput) -> t.GmailFullThread:
        max_messages = nonnegative_integer(input.get("maxMessages", 20), "maxMessages")
        max_chars = nonnegative_integer(input.get("maxBodyChars", 20000), "maxBodyChars")
        thread = await self.get_thread({"id": input["id"]})
        dropped = max(0, len(thread["messages"]) - max_messages)
        result: t.GmailFullThread = {"id": thread["id"], "messages": [], "truncated": dropped > 0}
        for m in thread["messages"][dropped:]:
            msg = await self.get_message({"id": m["id"]})
            encoded = msg["body"].encode("utf-16-le")
            if len(encoded) > max_chars * 2:
                msg["body"] = encoded[: max_chars * 2].decode("utf-16-le", errors="ignore")
                result["truncated"] = True
            result["messages"].append(msg)
        return result

    async def draft(self, input: t.DraftInput) -> t.DraftResult:
        row = await self.api.call(
            "/drafts",
            method="POST",
            body={"message": {"raw": raw_message(input["to"], input["subject"], input["body"])}},
        )
        return {"draftId": nullish(row.get("id"), "")}

    async def send(self, input: t.SendInput) -> t.SendResult:
        row = await self.api.call(
            "/messages/send",
            method="POST",
            body={"raw": raw_message(input["to"], input["subject"], input["body"])},
        )
        return {"messageId": nullish(row.get("id"), "")}

    async def reply(self, input: t.ReplyInput) -> t.ThreadReplyResult:
        orig = await self._metadata(input["messageId"], True)
        to, subject, headers = reply_headers(orig)
        payload = {
            "raw": raw_message(to, subject, input["body"], headers),
            **pick(orig, "threadId"),
        }
        row = await self.api.call("/messages/send", method="POST", body=payload)
        return {
            "messageId": nullish(row.get("id"), ""),
            "threadId": nullish(row.get("threadId"), nullish(orig.get("threadId"), "")),
        }

    async def draft_reply(self, input: t.DraftReplyInput) -> t.DraftReplyResult:
        if input.get("messageId"):
            orig = await self._metadata(input["messageId"], True)
        else:
            thread = await self.api.call("/threads/" + enc(input["threadId"]))
            messages = thread.get("messages", [])
            if not messages:
                raise ValueError(f"Gmail API: thread {input['threadId']} has no messages.")
            if self._self_address is None:
                profile = await self.api.call("/profile")
                self._self_address = str(nullish(profile.get("emailAddress"), "")).lower()
            me = self._self_address
            orig = next(
                (m for m in reversed(messages) if not me or me not in header(m, "From").lower()),
                messages[-1],
            )
        to, subject, headers = reply_headers(orig)
        if input.get("from"):
            headers["From"] = input["from"]
        row = await self.api.call(
            "/drafts",
            method="POST",
            body={
                "message": {
                    "threadId": input["threadId"],
                    "raw": raw_message(to, subject, input["body"], headers),
                }
            },
        )
        result: t.DraftReplyResult = {
            "draftId": nullish(row.get("id"), ""),
            "threadId": nullish((row.get("message") or {}).get("threadId"), input["threadId"]),
        }
        if "id" in (row.get("message") or {}):
            result["messageId"] = row["message"]["id"]
        return result

    async def forward(self, input: t.ForwardInput) -> t.ThreadReplyResult:
        full = await self.get_message({"id": input["messageId"]})
        lines = [input["note"], ""] if input.get("note") else []
        lines.extend(
            [
                "---------- Forwarded message ----------",
                "From: " + full["from"],
                "Date: " + full["date"],
                "Subject: " + full["subject"],
                "To: " + full["to"],
                "",
                full["body"],
            ]
        )
        subject = (
            full["subject"]
            if re.match("fwd:", full["subject"], re.I)
            else "Fwd: " + full["subject"]
        )
        row = await self.api.call(
            "/messages/send",
            method="POST",
            body={"raw": raw_message(input["to"], subject, "\n".join(lines))},
        )
        return {
            "messageId": nullish(row.get("id"), ""),
            "threadId": nullish(row.get("threadId"), ""),
        }

    async def label(self, input: t.LabelInput) -> t.LabelResult:
        await self.api.call(
            "/messages/" + enc(input["messageId"]) + "/modify",
            method="POST",
            body={
                "addLabelIds": input.get("addLabels", []),
                "removeLabelIds": input.get("removeLabels", []),
            },
        )
        return {"messageId": input["messageId"]}

    async def label_thread(self, input: t.LabelThreadInput) -> t.LabelThreadResult:
        await self.api.call(
            "/threads/" + enc(input["threadId"]) + "/modify",
            method="POST",
            body={
                "addLabelIds": input.get("addLabels", []),
                "removeLabelIds": input.get("removeLabels", []),
            },
        )
        return {"threadId": input["threadId"]}

    async def list_labels(self, input: t.ListLabelsInput) -> t.ListLabelsResult:
        row = await self.api.call("/labels")
        return {
            "labels": [
                {"id": nullish(v.get("id"), ""), "name": nullish(v.get("name"), "")}
                for v in row.get("labels", [])
            ]
        }

    async def create_label(self, input: t.CreateLabelInput) -> t.CreateLabelResult:
        row = await self.api.call("/labels", method="POST", body={"name": input["name"]})
        return {"id": nullish(row.get("id"), ""), "name": nullish(row.get("name"), input["name"])}

    async def archive(self, input: t.ArchiveInput) -> t.ArchiveResult:
        await self.api.call(
            "/messages/" + enc(input["messageId"]) + "/modify",
            method="POST",
            body={"removeLabelIds": ["INBOX"]},
        )
        return {"messageId": input["messageId"]}

    async def trash(self, input: t.TrashInput) -> t.TrashResult:
        row = await self.api.call("/messages/" + enc(input["messageId"]) + "/trash", method="POST")
        return {"messageId": nullish(row.get("id"), input["messageId"])}

    async def await_reply(self, input: t.AwaitReplyInput) -> t.GmailMessage:
        parts = [input["query"]] if input.get("query") else []
        if input.get("afterEpoch"):
            parts.append("after:" + str(math.floor(input["afterEpoch"] / 1000)))
        q = " ".join(parts).strip() or "newer_than:1d"
        row = await self.api.call("/messages?" + query({"q": q, "maxResults": "10"}))
        for stub in row.get("messages", []):
            if not stub.get("id"):
                continue
            msg = message(await self._metadata(stub["id"]))
            if input.get("threadId") and msg["threadId"] != input["threadId"]:
                continue
            return msg
        raise RuntimeError(
            "No reply yet for " + input.get("threadId", input.get("query", "the query"))
        )


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(gmail=Client(http))


GmailPort = Port
GmailClient = Client
GmailDeps = Deps
