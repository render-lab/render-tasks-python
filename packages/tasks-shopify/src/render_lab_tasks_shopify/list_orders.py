from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import ListOrdersInput, Order


async def list_orders_impl(
    ctx: TaskContext, input: ListOrdersInput, *, deps: Deps | None = None
) -> list[Order]:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.list_orders(input)


@app.task(name="shopify.listOrders", retry=SHOPIFY_RETRY)
async def list_orders(ctx: TaskContext, input: ListOrdersInput) -> list[Order]:
    return await list_orders_impl(ctx, input)
