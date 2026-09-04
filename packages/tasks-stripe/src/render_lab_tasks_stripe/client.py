"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import time
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx
from render_lab_tasks_core.http import HttpClient, enc, js_string, nullish, query, required

from . import types as t


def customer_id(raw: Any) -> str:
    return raw if isinstance(raw, str) else (raw or {}).get("id", "")


def invoice(raw: Any) -> t.InvoiceDTO:
    result: t.InvoiceDTO = {
        "id": raw.get("id", ""),
        "customerId": customer_id(raw.get("customer")),
        "amountDue": raw["amount_due"],
        "currency": raw["currency"],
        "status": nullish(raw.get("status"), ""),
        "attemptCount": raw["attempt_count"],
    }
    if raw.get("hosted_invoice_url"):
        result["hostedInvoiceUrl"] = raw["hosted_invoice_url"]
    return result


def customer(raw: Any) -> t.CustomerDTO:
    return {
        "id": raw["id"],
        "email": nullish(raw.get("email"), ""),
        "name": nullish(raw.get("name"), ""),
        "metadata": nullish(raw.get("metadata"), {}),
    }


def subscription(raw: Any) -> t.SubscriptionDTO:
    result: t.SubscriptionDTO = {
        "id": raw["id"],
        "status": raw["status"],
        "customerId": customer_id(raw.get("customer")),
        "items": [
            {
                "priceId": (item.get("price") or {}).get("id", ""),
                "quantity": nullish(item.get("quantity"), 1),
            }
            for item in raw["items"]["data"]
        ],
    }
    if "current_period_end" in raw:
        result["currentPeriodEnd"] = raw["current_period_end"]
    return result


def form(data: dict[str, Any]) -> str:
    pairs: list[tuple[str, str]] = []

    def visit(key: str, value: Any) -> None:
        if isinstance(value, dict):
            for child, item in value.items():
                visit(f"{key}[{child}]", item)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                visit(f"{key}[{index}]", item)
        elif value is not None:
            pairs.append(
                (key, "true" if value is True else "false" if value is False else js_string(value))
            )

    for key, value in data.items():
        visit(key, value)
    return urlencode(pairs)


class Port(Protocol):
    async def cancel_subscription(self, input: t.CancelSubscriptionInput) -> t.SubscriptionDTO: ...
    async def create_checkout_session(
        self, input: t.CreateCheckoutSessionInput
    ) -> t.CheckoutSessionDTO: ...
    async def create_customer(self, input: t.CreateCustomerInput) -> t.CustomerDTO: ...
    async def create_invoice(self, input: t.CreateInvoiceInput) -> t.InvoiceDTO: ...
    async def create_payment_intent(
        self, input: t.CreatePaymentIntentInput
    ) -> t.PaymentIntentDTO: ...
    async def dunning_step(self, input: t.DunningStepInput) -> t.DunningStepResult: ...
    async def get_customer(self, input: t.GetCustomerInput) -> t.CustomerDTO: ...
    async def get_failed_invoice(self, input: t.GetFailedInvoiceInput) -> t.InvoiceDTO: ...
    async def list_subscriptions(
        self, input: t.ListSubscriptionsInput
    ) -> list[t.SubscriptionDTO]: ...
    async def refund(self, input: t.RefundInput) -> t.RefundResult: ...
    async def retry_charge(self, input: t.RetryChargeInput) -> t.RetryChargeResult: ...
    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.WebhookEventDTO: ...


@dataclass(frozen=True)
class Deps:
    stripe: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://api.stripe.com/v1",
            auth=lambda: {
                "Authorization": "Bearer " + required(self.env, "STRIPE_API_KEY"),
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
                "Stripe-Version": "2025-02-24.acacia",
            },
            label="Stripe API",
        )
        self.now = time.time

    async def _post(self, path: str, data: dict[str, Any]) -> Any:
        return await self.api.call(
            path,
            method="POST",
            raw_body=form(data),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

    async def get_failed_invoice(self, input: t.GetFailedInvoiceInput) -> t.InvoiceDTO:
        return invoice(await self.api.call("/invoices/" + enc(input["invoiceId"])))

    async def _pay(self, id: str) -> t.InvoiceDTO:
        return invoice(await self._post("/invoices/" + enc(id) + "/pay", {}))

    async def retry_charge(self, input: t.RetryChargeInput) -> t.RetryChargeResult:
        result = await self._pay(input["invoiceId"])
        return {
            "invoiceId": result["id"],
            "status": result["status"],
            "paid": result["status"] == "paid",
            "attemptCount": result["attemptCount"],
        }

    async def dunning_step(self, input: t.DunningStepInput) -> t.DunningStepResult:
        await self.get_failed_invoice({"invoiceId": input["invoiceId"]})
        result = await self._pay(input["invoiceId"])
        outcome: t.DunningOutcome = (
            "recovered"
            if result["status"] == "paid"
            else "exhausted"
            if result["attemptCount"] >= nullish(input.get("maxAttempts"), 4)
            else "retrying"
        )
        output: t.DunningStepResult = {
            "invoiceId": result["id"],
            "outcome": outcome,
            "attemptCount": result["attemptCount"],
            "amountDue": result["amountDue"],
            "currency": result["currency"],
        }
        if result.get("hostedInvoiceUrl"):
            output["hostedInvoiceUrl"] = result["hostedInvoiceUrl"]
        return output

    async def refund(self, input: t.RefundInput) -> t.RefundResult:
        body = {
            target: input.get(source)
            for source, target in (
                ("chargeId", "charge"),
                ("paymentIntentId", "payment_intent"),
                ("reason", "reason"),
            )
            if input.get(source)
        }
        if input.get("amount") is not None:
            body["amount"] = input["amount"]
        raw = await self._post("/refunds", body)
        return {
            "refundId": raw["id"],
            "status": nullish(raw.get("status"), ""),
            "amount": raw["amount"],
            "currency": raw["currency"],
        }

    async def verify_webhook(self, input: t.VerifyWebhookInput) -> t.WebhookEventDTO:
        # No API client or API key is needed to authenticate an inbound event.
        secret = nullish(input.get("secret"), self.env.get("STRIPE_WEBHOOK_SECRET", ""))
        try:
            if not secret:
                raise ValueError("A webhook secret is required")
            pieces = [part.split("=", 1) for part in input["signature"].split(",")]
            timestamp = next(value for key, value in pieces if key == "t")
            expected = hmac.new(
                secret.encode(), (timestamp + "." + input["payload"]).encode(), hashlib.sha256
            ).hexdigest()
            if not any(
                key == "v1" and hmac.compare_digest(expected, value) for key, value in pieces
            ):
                raise ValueError("No signatures found matching the expected signature for payload")
            if math.floor(self.now()) - int(timestamp) > 300:
                raise ValueError("Timestamp outside the tolerance zone")
            raw = json.loads(input["payload"])
            return {
                "id": raw["id"],
                "type": raw["type"],
                "verified": True,
                "data": nullish(raw["data"].get("object"), {}),
            }
        except (ValueError, KeyError, TypeError, StopIteration) as error:
            raise ValueError(f"Stripe webhook signature verification failed: {error}") from None

    async def get_customer(self, input: t.GetCustomerInput) -> t.CustomerDTO:
        return customer(await self.api.call("/customers/" + enc(input["customerId"])))

    async def create_customer(self, input: t.CreateCustomerInput) -> t.CustomerDTO:
        return customer(
            await self._post(
                "/customers",
                {
                    "email": input["email"],
                    **{k: input[k] for k in ("name", "metadata") if input.get(k)},
                },
            )
        )

    async def list_subscriptions(self, input: t.ListSubscriptionsInput) -> list[t.SubscriptionDTO]:
        raw = await self.api.call(
            "/subscriptions?"
            + query(
                {
                    "customer": input["customerId"],
                    **({"status": input["status"]} if input.get("status") else {}),
                }
            )
        )
        return [subscription(item) for item in raw["data"]]

    async def cancel_subscription(self, input: t.CancelSubscriptionInput) -> t.SubscriptionDTO:
        path = "/subscriptions/" + enc(input["subscriptionId"])
        raw = (
            await self._post(path, {"cancel_at_period_end": True})
            if input.get("atPeriodEnd")
            else await self.api.call(path, method="DELETE")
        )
        return subscription(raw)

    async def create_invoice(self, input: t.CreateInvoiceInput) -> t.InvoiceDTO:
        return invoice(
            await self._post(
                "/invoices",
                {
                    "customer": input["customerId"],
                    **(
                        {"auto_advance": input["autoAdvance"]}
                        if input.get("autoAdvance") is not None
                        else {}
                    ),
                },
            )
        )

    async def create_payment_intent(self, input: t.CreatePaymentIntentInput) -> t.PaymentIntentDTO:
        body = {
            "amount": input["amount"],
            "currency": input["currency"],
            **{
                target: input.get(source)
                for source, target in (("customerId", "customer"), ("metadata", "metadata"))
                if input.get(source)
            },
        }
        raw = await self._post("/payment_intents", body)
        return {
            "id": raw["id"],
            "clientSecret": nullish(raw.get("client_secret"), ""),
            "status": raw["status"],
            "amount": raw["amount"],
            "currency": raw["currency"],
        }

    async def create_checkout_session(
        self, input: t.CreateCheckoutSessionInput
    ) -> t.CheckoutSessionDTO:
        raw = await self._post(
            "/checkout/sessions",
            {
                "line_items": [
                    {"price": item["priceId"], "quantity": item["quantity"]}
                    for item in input["lineItems"]
                ],
                "success_url": input["successUrl"],
                "cancel_url": input["cancelUrl"],
                "mode": nullish(input.get("mode"), "payment"),
            },
        )
        return {"id": raw["id"], "url": nullish(raw.get("url"), "")}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(stripe=Client(http))


StripePort = Port
StripeClient = Client
StripeDeps = Deps
