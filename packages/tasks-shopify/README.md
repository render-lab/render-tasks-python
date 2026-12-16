# render-lab-tasks-shopify

<!-- verification:start -->
> **Experimental · Unit tested · Python**
> No live checks recorded for these 12 operations. Unit tests use simulated dependencies.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/shopify/#verification)

**Before running these operations**

- `shopify.cancelOrder`, `shopify.fulfillOrder`, `shopify.refundOrder` — These actions can issue refunds or start fulfillment. Use a development store, test orders and a test payment method. Check order history before retrying.
- `shopify.createProduct`, `shopify.updateProduct`, `shopify.updateInventory` — Product and stock changes can affect the storefront. Test in a development store and check the variant and location.
<!-- verification:end -->

Unreleased Python port: **12 registered tasks** from
[render-lab/render-tasks](https://github.com/render-lab/render-tasks/tree/45f9c2d44bd28e01ae9813e0d2ff56ee6c533816/packages/tasks-shopify).
Python 3.12+, Render SDK 1.0.1. Requires core 0.1.1 or later.

From the repository root:

```sh
uv sync --all-packages --locked
```

Import `render_lab_tasks_shopify.tasks` to register tasks. The package root is inert.
Compose the exported `app` with `Workflows.from_workflows`; call tasks through
`ctx.run`. Every operation also exports `*_impl(ctx, input, *, deps=None)` for
injection. `Client(http, env)` accepts a caller-owned HTTPX client, and
`Deps(shopify=client)` injects it. Default dependencies open and close the HTTP
client per invocation; credentials are read lazily at use. No HTTP retries or
background vendor polling occur; `retry.py` owns the durable retry policies.

## Task surface

| Registered task | Python export |
| --- | --- |
| `shopify.cancelOrder` | `cancel_order` |
| `shopify.createProduct` | `create_product` |
| `shopify.fulfillOrder` | `fulfill_order` |
| `shopify.getCustomer` | `get_customer` |
| `shopify.getOrder` | `get_order` |
| `shopify.getProduct` | `get_product` |
| `shopify.listOrders` | `list_orders` |
| `shopify.listProducts` | `list_products` |
| `shopify.refundOrder` | `refund_order` |
| `shopify.searchCustomers` | `search_customers` |
| `shopify.updateInventory` | `update_inventory` |
| `shopify.updateProduct` | `update_product` |

Typed JSON inputs and results are in `types.py`. Task names and JSON field names
match the pinned source; Python function names use snake_case.

## Environment

| Variable | Requirement |
| --- | --- |
| `SHOPIFY_STORE` | Required store hostname, e.g. example.myshopify.com; no scheme. |
| `SHOPIFY_ACCESS_TOKEN` | Required Admin API access token. |

## Behavior and limits

Preserves the source Admin REST API version 2024-10 and its request shapes. Shopify can fall forward from retired versions; current compatibility is not established. Legacy order fulfillment, minimal refund transaction fields, and inventory permissions require test-store verification. The source retries inventory adjustments and refunds despite non-idempotent effects; do not treat a retry as exactly-once behavior. These inherited risks are tracked in the testing backlog.

## Verification

All registered tasks have hermetic contract fixtures executed independently against
the pinned TS implementation. SDK-backed tasks also have explicit HTTP request
fixtures. See `tests/test_batch3_contracts.py` and `tests/test_batch3_edges.py`.
These are not live vendor results.

Vendor webhooks subpaths and other registration-free TS exports are outside this
batch unless explicitly listed above. Full registered-task coverage does not
imply all supporting exports are ported.

Pending scopes, test resources, replay, and hosted checks are in the
[live-testing backlog](https://github.com/render-lab/render-tasks-python/issues/1)
and [verification tracker](../../docs/verification-tracker.md).

## Webhook adapter

`render_lab_tasks_shopify.webhooks.shopify_adapter(on_event, ...)` returns a
registration-free adapter for `render_lab_triggers`. The callback receives the
verified event and returns `{"task": "namespace.task", "args": [event]}` or `None`.
The signing credential `SHOPIFY_WEBHOOK_SECRET` is read inside verification unless
provided explicitly. Importing this module does not register tasks. Signature
checks use the raw body; live delivery remains in the testing backlog.

## Installation

```sh
pip install render-lab-tasks-shopify
```
