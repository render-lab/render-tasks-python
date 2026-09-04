"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Protocol
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

import httpx
from render_lab_tasks_core.http import ApiError, HttpClient, enc, nullish

from . import types as t
from .webhook_validation import verify_twilio_request


def iso(value: Any) -> str | None:
    if value is None:
        return None
    try:
        try:
            date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            date = parsedate_to_datetime(value)
        return date.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    except (ValueError, TypeError, AttributeError, OverflowError):
        return None


def token(value: str | None, base: str = "") -> str | None:
    if not value:
        return None
    parsed = urlsplit(urljoin(base, value))
    return parse_qs(parsed.query).get("PageToken", [None])[0] if parsed.scheme else None


def page_size(value: float | None) -> int:
    if value is None:
        return 50
    if isinstance(value, bool) or not 1 <= value <= 1000 or int(value) != value:
        raise ValueError(f"pageSize must be an integer between 1 and 1000; got {value}.")
    return int(value)


def message(raw: Any) -> t.TwilioMessage:
    status = raw["status"]
    if status not in (
        "accepted",
        "scheduled",
        "queued",
        "sending",
        "sent",
        "delivered",
        "read",
        "undelivered",
        "failed",
        "canceled",
        "receiving",
        "received",
    ):
        raise ValueError(f"Twilio returned an unrecognized message status: {status}")
    return {
        "sid": raw["sid"],
        "from": nullish(raw.get("from"), ""),
        "to": nullish(raw.get("to"), ""),
        "body": nullish(raw.get("body"), ""),
        "status": status,
        "direction": nullish(raw.get("direction"), ""),
        "errorCode": raw.get("error_code"),
        "errorMessage": raw.get("error_message"),
        "dateCreated": iso(raw.get("date_created")),
        "dateUpdated": iso(raw.get("date_updated")),
        "dateSent": iso(raw.get("date_sent")),
        "numSegments": nullish(raw.get("num_segments"), ""),
        "price": raw.get("price"),
        "priceUnit": raw.get("price_unit"),
    }


def conversation(raw: Any, sid: str) -> t.ConversationMessage:
    return {
        "sid": raw["sid"],
        "conversationSid": nullish(raw.get("conversation_sid"), sid),
        "author": nullish(raw.get("author"), ""),
        "body": nullish(raw.get("body"), ""),
        "index": raw["index"],
        "createdAt": iso(raw.get("date_created")),
    }


def verification(raw: Any) -> t.Verification:
    status = raw["status"]
    if status not in ("pending", "approved", "canceled"):
        raise ValueError(f"Twilio returned an unrecognized verification status: {status}")
    return {
        "sid": raw["sid"],
        "to": raw["to"],
        "channel": raw["channel"],
        "status": status,
        "valid": raw["valid"],
    }


class Port(Protocol):
    async def await_message_delivery(
        self, input: t.AwaitMessageDeliveryInput
    ) -> t.TwilioMessage: ...
    async def cancel_scheduled_message(
        self, input: t.CancelScheduledMessageInput
    ) -> t.CancelScheduledMessageResult: ...
    async def check_verification(self, input: t.CheckVerificationInput) -> t.Verification: ...
    async def get_message(self, input: t.GetMessageInput) -> t.TwilioMessage: ...
    async def list_conversation_messages(
        self, input: t.ListConversationMessagesInput
    ) -> t.ConversationMessagePage: ...
    async def list_messages(self, input: t.ListMessagesInput) -> t.MessagePage: ...
    async def reply_to_conversation(
        self, input: t.ReplyToConversationInput
    ) -> t.ConversationMessage: ...
    async def send_message(self, input: t.SendMessageInput) -> t.TwilioMessage: ...
    async def start_verification(self, input: t.StartVerificationInput) -> t.Verification: ...
    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult: ...


@dataclass(frozen=True)
class Deps:
    twilio: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http

    def _required(self, key: str) -> str:
        value = self.env.get(key)
        if not value:
            raise ValueError(
                f"{key} is not set. Twilio tasks read it lazily on first use; set "
                f"it in the environment."
            )
        return value

    def _api(self, base: str) -> HttpClient:
        def auth() -> dict[str, str]:
            account = self._required("TWILIO_ACCOUNT_SID")
            token = self._required("TWILIO_AUTH_TOKEN")
            return {
                "Accept": "application/json",
                "Accept-Charset": "utf-8",
                "Authorization": "Basic "
                + base64.b64encode(f"{account}:{token}".encode()).decode(),
            }

        return HttpClient(self.http, base, auth=auth, label="Twilio API")

    def _messages(self) -> HttpClient:
        account = self._required("TWILIO_ACCOUNT_SID")
        return self._api("https://api.twilio.com/2010-04-01/Accounts/" + enc(account))

    async def _post(self, api: HttpClient, path: str, params: dict[str, Any]) -> Any:
        return await api.call(
            path,
            method="POST",
            raw_body=urlencode(params, doseq=True),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    async def send_message(self, input: t.SendMessageInput) -> t.TwilioMessage:
        if bool(input.get("from")) == bool(input.get("messagingServiceSid")):
            raise ValueError(
                "sendMessage requires exactly one of `from` and `messagingServiceSid`."
            )
        if "sendAt" in input:
            if not input.get("messagingServiceSid"):
                raise ValueError("Scheduling a message requires `messagingServiceSid`.")
            if iso(input["sendAt"]) is None:
                raise ValueError(f"sendAt must be an ISO 8601 timestamp; got {input['sendAt']}.")
        params: dict[str, Any] = {"To": input["to"], "Body": input["body"]}
        for key, field in (
            ("from", "From"),
            ("messagingServiceSid", "MessagingServiceSid"),
            ("mediaUrls", "MediaUrl"),
            ("statusCallback", "StatusCallback"),
        ):
            if input.get(key):
                params[field] = input.get(key)
        if input.get("sendAt"):
            params.update(
                ScheduleType="fixed", SendAt=str(iso(input["sendAt"])).split(".")[0] + "Z"
            )
        return message(await self._post(self._messages(), "/Messages.json", params))

    async def get_message(self, input: t.GetMessageInput) -> t.TwilioMessage:
        return message(
            await self._messages().call("/Messages/" + enc(input["messageSid"]) + ".json")
        )

    async def list_messages(self, input: t.ListMessagesInput) -> t.MessagePage:
        params: dict[str, Any] = {"PageSize": page_size(input.get("pageSize"))}
        for key, field in (("to", "To"), ("from", "From"), ("pageToken", "PageToken")):
            if input.get(key):
                params[field] = input.get(key)
        for key, field in (("dateSentAfter", "DateSent>"), ("dateSentBefore", "DateSent<")):
            if input.get(key):
                value = iso(input.get(key))
                params[field] = value.split(".")[0] + "Z" if value else "Invalid Date"
        raw = await self._messages().call("/Messages.json?" + urlencode(params))
        return {
            "messages": [message(row) for row in raw["messages"]],
            "nextPageToken": token(raw.get("next_page_uri"), "https://api.twilio.com"),
        }

    async def await_message_delivery(self, input: t.AwaitMessageDeliveryInput) -> t.TwilioMessage:
        result = await self.get_message(input)
        sid, status = result["sid"], result["status"]
        rank = {"sent": 0, "delivered": 1, "read": 2}
        if status in rank and rank[status] >= rank[input["target"]]:
            return result
        if status in ("undelivered", "failed", "canceled"):
            raise ValueError(
                f"Twilio message {sid} ended in terminal status {status} "
                f"(errorCode={nullish(result['errorCode'], 'null')}, "
                f"errorMessage={nullish(result['errorMessage'], 'null')})."
            )
        if status in ("receiving", "received"):
            raise ValueError(
                f"Twilio message {sid} is inbound ({status}); awaitMessageDelivery "
                f"only applies to outbound messages."
            )
        raise ValueError(f"Twilio message {sid} is {status}; waiting for {input['target']}.")

    async def cancel_scheduled_message(
        self, input: t.CancelScheduledMessageInput
    ) -> t.CancelScheduledMessageResult:
        try:
            result = message(
                await self._post(
                    self._messages(),
                    "/Messages/" + enc(input["messageSid"]) + ".json",
                    {"Status": "canceled"},
                )
            )
        except ApiError:
            result = await self.get_message(input)
            if result["status"] != "canceled":
                raise
        return {"message": result, "canceled": True}

    def _conversation(
        self, input: t.ReplyToConversationInput | t.ListConversationMessagesInput
    ) -> tuple[HttpClient, str]:
        sid = input.get("serviceSid", self.env.get("TWILIO_CONVERSATIONS_SERVICE_SID"))
        path = (
            "/v1"
            + ("/Services/" + enc(sid) if sid else "")
            + "/Conversations/"
            + enc(input["conversationSid"])
            + "/Messages"
        )
        return self._api("https://conversations.twilio.com"), path

    async def reply_to_conversation(
        self, input: t.ReplyToConversationInput
    ) -> t.ConversationMessage:
        api, path = self._conversation(input)
        return conversation(
            await self._post(api, path, {"Author": input["author"], "Body": input["body"]}),
            input["conversationSid"],
        )

    async def list_conversation_messages(
        self, input: t.ListConversationMessagesInput
    ) -> t.ConversationMessagePage:
        api, path = self._conversation(input)
        params: dict[str, Any] = {"PageSize": page_size(input.get("pageSize"))}
        for key, field in (("order", "Order"), ("pageToken", "PageToken")):
            if input.get(key):
                params[field] = input.get(key)
        raw = await api.call(path + "?" + urlencode(params))
        return {
            "messages": [conversation(row, input["conversationSid"]) for row in raw["messages"]],
            "nextPageToken": token((raw.get("meta") or {}).get("next_page_url")),
        }

    def _verify(self, service: str | None) -> tuple[HttpClient, str]:
        sid = nullish(service, self.env.get("TWILIO_VERIFY_SERVICE_SID"))
        if not sid:
            raise ValueError(
                "Twilio Verify requires a service SID. Pass `serviceSid` or set "
                "TWILIO_VERIFY_SERVICE_SID."
            )
        return self._api("https://verify.twilio.com"), "/v2/Services/" + enc(sid)

    async def start_verification(self, input: t.StartVerificationInput) -> t.Verification:
        api, path = self._verify(input.get("serviceSid"))
        params = {"To": input["to"], "Channel": input["channel"]}
        if input.get("locale"):
            params["Locale"] = input["locale"]
        if input.get("customFriendlyName"):
            params["CustomFriendlyName"] = input["customFriendlyName"]
        return verification(await self._post(api, path + "/Verifications", params))

    async def check_verification(self, input: t.CheckVerificationInput) -> t.Verification:
        api, path = self._verify(input.get("serviceSid"))
        return verification(
            await self._post(
                api, path + "/VerificationCheck", {"To": input["to"], "Code": input["code"]}
            )
        )

    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.VerifyWebhookResult:
        auth = self.env.get("TWILIO_AUTH_TOKEN")
        if not auth:
            raise ValueError(
                "TWILIO_AUTH_TOKEN is not set. Twilio webhook verification reads "
                "it lazily on first use; set it in the environment."
            )
        return {"valid": verify_twilio_request(input, auth)}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(twilio=Client(http))


TwilioPort = Port
TwilioClient = Client
TwilioDeps = Deps
