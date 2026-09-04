from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import CancelOrderInput, Order


async def cancel_order_impl(
    ctx: TaskContext, input: CancelOrderInput, *, deps: Deps | None = None
) -> Order:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.cancel_order(input)


@app.task(name="shopify.cancelOrder", retry=SHOPIFY_RETRY)
async def cancel_order(ctx: TaskContext, input: CancelOrderInput) -> Order:
    return await cancel_order_impl(ctx, input)
