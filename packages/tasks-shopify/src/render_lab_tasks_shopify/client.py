"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import (
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    query,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def string_id(row: Mapping[str, Any]) -> str:
    return js_string(row["id"]) if "id" in row else ""


def order(value: Any) -> t.Order:
    row = obj(value)
    return {
        "id": string_id(row),
        "name": nullish(row.get("name"), ""),
        "email": row.get("email"),
        "financialStatus": nullish(row.get("financial_status"), ""),
        "fulfillmentStatus": row.get("fulfillment_status"),
        "totalPrice": nullish(row.get("total_price"), ""),
        "currency": nullish(row.get("currency"), ""),
        "lineItems": [
            {
                "id": string_id(v),
                "title": nullish(v.get("title"), ""),
                "quantity": nullish(v.get("quantity"), 0),
                "sku": v.get("sku"),
            }
            for v in array(row.get("line_items"))
        ],
    }


def product(value: Any) -> t.Product:
    row = obj(value)
    return {
        "id": string_id(row),
        "title": nullish(row.get("title"), ""),
        "status": nullish(row.get("status"), ""),
        "handle": nullish(row.get("handle"), ""),
        "variants": [
            {
                "id": string_id(v),
                "price": nullish(v.get("price"), ""),
                "sku": v.get("sku"),
                "inventoryQuantity": nullish(v.get("inventory_quantity"), 0),
            }
            for v in array(row.get("variants"))
        ],
    }


def customer(value: Any) -> t.Customer:
    row = obj(value)
    return {
        "id": string_id(row),
        "email": row.get("email"),
        "firstName": row.get("first_name"),
        "lastName": row.get("last_name"),
        "ordersCount": nullish(row.get("orders_count"), 0),
    }


def product_body(input: Mapping[str, Any]) -> dict[str, Any]:
    body = pick(input, "title", "status", "handle")
    if "variants" in input:
        body["variants"] = [
            {
                **pick(v, "price", "sku"),
                **(
                    {"inventory_quantity": v["inventoryQuantity"]}
                    if "inventoryQuantity" in v
                    else {}
                ),
            }
            for v in input["variants"]
        ]
    return body


class Port(Protocol):
    async def cancel_order(self, input: t.CancelOrderInput) -> t.Order: ...
    async def create_product(self, input: t.CreateProductInput) -> t.Product: ...
    async def fulfill_order(self, input: t.FulfillOrderInput) -> t.FulfillResult: ...
    async def get_customer(self, input: t.GetCustomerInput) -> t.Customer: ...
    async def get_order(self, input: t.GetOrderInput) -> t.Order: ...
    async def get_product(self, input: t.GetProductInput) -> t.Product: ...
    async def list_orders(self, input: t.ListOrdersInput) -> list[t.Order]: ...
    async def list_products(self, input: t.ListProductsInput) -> list[t.Product]: ...
    async def refund_order(self, input: t.RefundOrderInput) -> t.RefundResult: ...
    async def search_customers(self, input: t.SearchCustomersInput) -> list[t.Customer]: ...
    async def update_inventory(self, input: t.UpdateInventoryInput) -> t.UpdateInventoryResult: ...
    async def update_product(self, input: t.UpdateProductInput) -> t.Product: ...


@dataclass(frozen=True)
class Deps:
    shopify: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            lambda: "https://" + required(self.env, "SHOPIFY_STORE") + "/admin/api/2024-10",
            auth=lambda: {"X-Shopify-Access-Token": required(self.env, "SHOPIFY_ACCESS_TOKEN")},
            label="Shopify API",
        )

    async def get_order(self, input: t.GetOrderInput) -> t.Order:
        row = await self.api.call("/orders/" + enc(input["orderId"]) + ".json")
        return order(obj(row).get("order"))

    async def list_orders(self, input: t.ListOrdersInput) -> list[t.Order]:
        row = await self.api.call(
            "/orders.json?"
            + query({"status": input.get("status", "any"), "limit": input.get("limit", 20)})
        )
        return [order(v) for v in array(obj(row).get("orders"))]

    async def fulfill_order(self, input: t.FulfillOrderInput) -> t.FulfillResult:
        body: dict[str, Any] = {"notify_customer": True}
        if "trackingNumber" in input:
            body["tracking_number"] = input["trackingNumber"]
        row = await self.api.call(
            "/orders/" + enc(input["orderId"]) + "/fulfillments.json",
            method="POST",
            body={"fulfillment": body},
        )
        f = obj(obj(row).get("fulfillment"))
        return {
            "orderId": input["orderId"],
            "fulfillmentId": string_id(f),
            "status": nullish(f.get("status"), ""),
        }

    async def update_inventory(self, input: t.UpdateInventoryInput) -> t.UpdateInventoryResult:
        row = await self.api.call(
            "/inventory_levels/adjust.json",
            method="POST",
            body={
                "inventory_item_id": input["inventoryItemId"],
                "location_id": input["locationId"],
                "available_adjustment": input["delta"],
            },
        )
        return {
            "inventoryItemId": input["inventoryItemId"],
            "available": nullish(obj(obj(row).get("inventory_level")).get("available"), 0),
        }

    async def refund_order(self, input: t.RefundOrderInput) -> t.RefundResult:
        body: dict[str, Any] = {"notify": True}
        if "amount" in input:
            body["transactions"] = [{"amount": input["amount"], "kind": "refund"}]
        row = await self.api.call(
            "/orders/" + enc(input["orderId"]) + "/refunds.json",
            method="POST",
            body={"refund": body},
        )
        refund = obj(obj(row).get("refund"))
        transactions = array(refund.get("transactions"))
        tx = obj(transactions[0]) if transactions else {}
        return {
            "id": string_id(refund),
            "orderId": input["orderId"],
            "amount": nullish(tx.get("amount"), input.get("amount", "")),
        }

    async def cancel_order(self, input: t.CancelOrderInput) -> t.Order:
        row = await self.api.call(
            "/orders/" + enc(input["orderId"]) + "/cancel.json",
            method="POST",
            body=pick(input, "reason"),
        )
        return order(obj(row).get("order"))

    async def get_product(self, input: t.GetProductInput) -> t.Product:
        row = await self.api.call("/products/" + enc(input["productId"]) + ".json")
        return product(obj(row).get("product"))

    async def list_products(self, input: t.ListProductsInput) -> list[t.Product]:
        row = await self.api.call("/products.json?" + query({"limit": input.get("limit", 20)}))
        return [product(v) for v in array(obj(row).get("products"))]

    async def create_product(self, input: t.CreateProductInput) -> t.Product:
        row = await self.api.call(
            "/products.json", method="POST", body={"product": product_body(input)}
        )
        return product(obj(row).get("product"))

    async def update_product(self, input: t.UpdateProductInput) -> t.Product:
        row = await self.api.call(
            "/products/" + enc(input["productId"]) + ".json",
            method="PUT",
            body={"product": product_body(input)},
        )
        return product(obj(row).get("product"))

    async def get_customer(self, input: t.GetCustomerInput) -> t.Customer:
        row = await self.api.call("/customers/" + enc(input["customerId"]) + ".json")
        return customer(obj(row).get("customer"))

    async def search_customers(self, input: t.SearchCustomersInput) -> list[t.Customer]:
        row = await self.api.call(
            "/customers/search.json?"
            + query({"query": input["query"], "limit": input.get("limit", 20)})
        )
        return [customer(v) for v in array(obj(row).get("customers"))]


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(shopify=Client(http))


ShopifyPort = Port
ShopifyClient = Client
ShopifyDeps = Deps
