"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import binascii
import hmac
import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from html import escape
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import (
    HttpClient,
    enc,
    js_string,
    loads_json,
    nullish,
    pick,
    required,
)

from . import types as t


class InboxPort(Protocol):
    async def find_reply(self, input: t.AwaitReplyInput) -> t.ReplyDTO | None: ...


def decode64(value: str) -> bytes:
    try:
        return base64.b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, binascii.Error):
        return b""


def email_body(input: t.SendInput) -> dict[str, Any]:
    body = pick(input, "to", "from", "subject", "text", "html", "headers")
    if "replyTo" in input:
        body["reply_to"] = input["replyTo"]
    return body


def demo(input: t.SendInput) -> None:
    to = ", ".join(input["to"]) if isinstance(input["to"], list) else input["to"]
    print(f"[email {to}] {input['subject']}")


class Port(Protocol):
    async def add_contact(self, input: t.AddContactInput) -> t.ContactResult: ...
    async def await_reply(self, input: t.AwaitReplyInput) -> t.AwaitReplyResult: ...
    async def create_broadcast(self, input: t.CreateBroadcastInput) -> t.BroadcastResult: ...
    async def get_delivery_status(self, input: t.DeliveryStatusInput) -> t.DeliveryStatusResult: ...
    async def list_audiences(self, input: t.ListAudiencesInput) -> list[t.AudienceDTO]: ...
    async def send(self, input: t.SendInput) -> t.SendResult: ...
    async def send_batch(self, input: t.SendBatchInput) -> t.SendBatchResult: ...
    async def send_broadcast(self, input: t.SendBroadcastInput) -> t.BroadcastResult: ...
    async def template(self, input: t.TemplateInput) -> t.TemplateResult: ...
    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult: ...


@dataclass(frozen=True)
class Deps:
    resend: Port
    inbox: InboxPort | None = None


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://api.resend.com",
            auth=lambda: {"authorization": "Bearer " + required(self.env, "RESEND_API_KEY")},
            label="Resend",
        )

    async def send(self, input: t.SendInput) -> t.SendResult:
        if not self.env.get("RESEND_API_KEY"):
            demo(input)
            return {"id": None, "delivered": False}
        row = await self.api.call("/emails", method="POST", body=email_body(input))
        return {"id": row.get("id"), "delivered": True}

    async def send_batch(self, input: t.SendBatchInput) -> t.SendBatchResult:
        if not self.env.get("RESEND_API_KEY"):
            for msg in input["messages"]:
                demo(msg)
            return {"ids": []}
        row = await self.api.call(
            "/emails/batch", method="POST", body=[email_body(m) for m in input["messages"]]
        )
        return {
            "ids": [
                d["id"]
                for d in row.get("data", [])
                if isinstance(d, dict) and isinstance(d.get("id"), str)
            ]
        }

    async def create_broadcast(self, input: t.CreateBroadcastInput) -> t.BroadcastResult:
        body = pick(input, "from", "subject", "html", "text", "name")
        body["audience_id"] = input["audienceId"]
        if "replyTo" in input:
            body["reply_to"] = input["replyTo"]
        row = await self.api.call("/broadcasts", method="POST", body=body)
        return {"id": nullish(row.get("id"), "")}

    async def send_broadcast(self, input: t.SendBroadcastInput) -> t.BroadcastResult:
        body = {"scheduled_at": input["scheduledAt"]} if "scheduledAt" in input else {}
        row = await self.api.call(
            "/broadcasts/" + enc(input["id"]) + "/send", method="POST", body=body
        )
        return {"id": nullish(row.get("id"), input["id"])}

    async def add_contact(self, input: t.AddContactInput) -> t.ContactResult:
        body = pick(input, "email", "unsubscribed")
        for key, target in [("firstName", "first_name"), ("lastName", "last_name")]:
            if key in input:
                body[target] = dict(input)[key]
        row = await self.api.call(
            "/audiences/" + enc(input["audienceId"]) + "/contacts", method="POST", body=body
        )
        return {"id": nullish(row.get("id"), "")}

    async def list_audiences(self, input: t.ListAudiencesInput) -> list[t.AudienceDTO]:
        row = await self.api.call("/audiences")
        return [
            {
                "id": a.get("id") if isinstance(a.get("id"), str) else "",
                "name": a.get("name") if isinstance(a.get("name"), str) else "",
            }
            for a in row.get("data", [])
        ]

    async def get_delivery_status(self, input: t.DeliveryStatusInput) -> t.DeliveryStatusResult:
        row = await self.api.call("/emails/" + enc(input["id"]))
        result: t.DeliveryStatusResult = {
            "id": row.get("id") if isinstance(row.get("id"), str) else input["id"],
            "status": row.get("last_event")
            if isinstance(row.get("last_event"), str)
            else "unknown",
        }
        if isinstance(row.get("last_event"), str):
            result["lastEvent"] = row["last_event"]
        return result

    async def await_reply(self, input: t.AwaitReplyInput) -> t.AwaitReplyResult:
        raise ValueError(
            "No inbox configured for resend.awaitReply. Inject deps.inbox with an "
            "InboxPort (POC limitation: there is no default inbox provider)."
        )

    async def template(self, input: t.TemplateInput) -> t.TemplateResult:
        data = input.get("data", {})

        def substitute(value: str) -> str:
            return re.sub(
                r"\{\{\s*([\w.-]+)\s*\}\}",
                lambda m: js_string(data[m[1]]) if m[1] in data else m[0],
                value,
                flags=re.ASCII,
            )

        text = substitute(input["body"])
        html = "\n".join(
            "<p>" + escape(line, quote=True).replace("&#x27;", "&#39;") + "</p>"
            for line in text.split("\n")
            if line.strip()
        )
        return {"subject": substitute(input["subject"]), "text": text, "html": html}

    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult:
        secret = input.get("secret", self.env.get("RESEND_WEBHOOK_SECRET"))
        if not secret:
            raise ValueError(
                "RESEND_WEBHOOK_SECRET required to verify a Resend (Svix) webhook signature."
            )
        headers = input["headers"]
        id, timestamp, signature = (
            str(headers.get(k, "")) for k in ("svix-id", "svix-timestamp", "svix-signature")
        )
        if not id or not timestamp or not signature:
            raise ValueError(
                "Missing svix-id / svix-timestamp / svix-signature header on Resend webhook."
            )
        key = decode64(secret.removeprefix("whsec_"))
        expected = hmac.new(key, f"{id}.{timestamp}.{input['payload']}".encode(), "sha256").digest()
        if not any(
            hmac.compare_digest(decode64(part[3:]), expected)
            for part in signature.split(" ")
            if part.startswith("v1,")
        ):
            raise ValueError("Invalid Resend webhook signature.")
        parsed = loads_json(input["payload"])
        data = parsed.get("data") if isinstance(parsed, dict) else None
        resource_id = id
        if isinstance(data, dict):
            resource_id = next(
                (data[k] for k in ("email_id", "id") if isinstance(data.get(k), str) and data[k]),
                id,
            )
        return {
            "id": resource_id,
            "type": str(parsed.get("type"))
            if isinstance(parsed, dict) and isinstance(parsed.get("type"), str)
            else "",
            "verified": True,
            "data": data,
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(resend=Client(http))


ResendPort = Port
ResendClient = Client
ResendDeps = Deps
