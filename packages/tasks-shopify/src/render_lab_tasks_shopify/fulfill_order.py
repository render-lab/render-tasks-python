from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import FulfillOrderInput, FulfillResult


async def fulfill_order_impl(
    ctx: TaskContext, input: FulfillOrderInput, *, deps: Deps | None = None
) -> FulfillResult:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.fulfill_order(input)


@app.task(name="shopify.fulfillOrder", retry=SHOPIFY_RETRY)
async def fulfill_order(ctx: TaskContext, input: FulfillOrderInput) -> FulfillResult:
    return await fulfill_order_impl(ctx, input)
