"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import NotRequired, TypedDict


class OrderLineItem(TypedDict):
    id: str
    title: str
    quantity: float
    sku: str | None


class Order(TypedDict):
    id: str
    name: str
    email: str | None
    financialStatus: str
    fulfillmentStatus: str | None
    totalPrice: str
    currency: str
    lineItems: list[OrderLineItem]


class GetOrderInput(TypedDict):
    orderId: str


class ListOrdersInput(TypedDict):
    status: NotRequired[str]
    limit: NotRequired[float]


class FulfillOrderInput(TypedDict):
    orderId: str
    trackingNumber: NotRequired[str]


class FulfillResult(TypedDict):
    orderId: str
    fulfillmentId: str
    status: str


class UpdateInventoryInput(TypedDict):
    inventoryItemId: str
    locationId: str
    delta: float


class UpdateInventoryResult(TypedDict):
    inventoryItemId: str
    available: float


class RefundOrderInput(TypedDict):
    orderId: str
    amount: NotRequired[str]


class RefundResult(TypedDict):
    id: str
    orderId: str
    amount: str


class CancelOrderInput(TypedDict):
    orderId: str
    reason: NotRequired[str]


class ProductVariant(TypedDict):
    id: str
    price: str
    sku: str | None
    inventoryQuantity: float


class Product(TypedDict):
    id: str
    title: str
    status: str
    handle: str
    variants: list[ProductVariant]


class ProductVariantInput(TypedDict):
    price: NotRequired[str]
    sku: NotRequired[str]
    inventoryQuantity: NotRequired[float]


class ProductInput(TypedDict):
    title: NotRequired[str]
    status: NotRequired[str]
    handle: NotRequired[str]
    variants: NotRequired[list[ProductVariantInput]]


class GetProductInput(TypedDict):
    productId: str


class ListProductsInput(TypedDict):
    limit: NotRequired[float]


class CreateProductInput(TypedDict):
    title: str
    status: NotRequired[str]
    handle: NotRequired[str]
    variants: NotRequired[list[ProductVariantInput]]


class UpdateProductInput(ProductInput):
    productId: str


class Customer(TypedDict):
    id: str
    email: str | None
    firstName: str | None
    lastName: str | None
    ordersCount: float


class GetCustomerInput(TypedDict):
    customerId: str


class SearchCustomersInput(TypedDict):
    query: str
    limit: NotRequired[float]
