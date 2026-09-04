from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import GetOrderInput, Order


async def get_order_impl(
    ctx: TaskContext, input: GetOrderInput, *, deps: Deps | None = None
) -> Order:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.get_order(input)


@app.task(name="shopify.getOrder", retry=SHOPIFY_RETRY)
async def get_order(ctx: TaskContext, input: GetOrderInput) -> Order:
    return await get_order_impl(ctx, input)
