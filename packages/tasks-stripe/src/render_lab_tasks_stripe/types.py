"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict


class InvoiceDTO(TypedDict):
    id: str
    customerId: str
    amountDue: float
    currency: str
    status: str
    attemptCount: float
    hostedInvoiceUrl: NotRequired[str]


class GetFailedInvoiceInput(TypedDict):
    invoiceId: str


class RetryChargeInput(TypedDict):
    invoiceId: str


class RetryChargeResult(TypedDict):
    invoiceId: str
    status: str
    paid: bool
    attemptCount: float


type DunningOutcome = Literal["recovered"] | Literal["retrying"] | Literal["exhausted"]


class DunningStepInput(TypedDict):
    invoiceId: str
    maxAttempts: NotRequired[float]


class DunningStepResult(TypedDict):
    invoiceId: str
    outcome: DunningOutcome
    attemptCount: float
    amountDue: float
    currency: str
    hostedInvoiceUrl: NotRequired[str]


class RefundInput(TypedDict):
    chargeId: NotRequired[str]
    paymentIntentId: NotRequired[str]
    amount: NotRequired[float]
    reason: NotRequired[
        Literal["duplicate"] | Literal["fraudulent"] | Literal["requested_by_customer"]
    ]


class RefundResult(TypedDict):
    refundId: str
    status: str
    amount: float
    currency: str


class WebhookEventDTO(TypedDict):
    id: str
    type: str
    verified: Literal[True]
    data: dict[str, Any]


class VerifyWebhookInput(TypedDict):
    payload: str
    signature: str
    secret: NotRequired[str]


class CustomerDTO(TypedDict):
    id: str
    email: str
    name: str
    metadata: dict[str, str]


class GetCustomerInput(TypedDict):
    customerId: str


class CreateCustomerInput(TypedDict):
    email: str
    name: NotRequired[str]
    metadata: NotRequired[dict[str, str]]


class SubscriptionItemDTO(TypedDict):
    priceId: str
    quantity: float


class SubscriptionDTO(TypedDict):
    id: str
    status: str
    customerId: str
    currentPeriodEnd: NotRequired[float]
    items: list[SubscriptionItemDTO]


class ListSubscriptionsInput(TypedDict):
    customerId: str
    status: NotRequired[str]


class CancelSubscriptionInput(TypedDict):
    subscriptionId: str
    atPeriodEnd: NotRequired[bool]


class CreateInvoiceInput(TypedDict):
    customerId: str
    autoAdvance: NotRequired[bool]


class PaymentIntentDTO(TypedDict):
    id: str
    clientSecret: str
    status: str
    amount: float
    currency: str


class CreatePaymentIntentInput(TypedDict):
    amount: float
    currency: str
    customerId: NotRequired[str]
    metadata: NotRequired[dict[str, str]]


class CheckoutLineItem(TypedDict):
    priceId: str
    quantity: float


class CheckoutSessionDTO(TypedDict):
    id: str
    url: str


class CreateCheckoutSessionInput(TypedDict):
    lineItems: list[CheckoutLineItem]
    successUrl: str
    cancelUrl: str
    mode: NotRequired[Literal["payment"] | Literal["subscription"] | Literal["setup"]]
