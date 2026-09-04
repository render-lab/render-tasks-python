from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import RefundOrderInput, RefundResult


async def refund_order_impl(
    ctx: TaskContext, input: RefundOrderInput, *, deps: Deps | None = None
) -> RefundResult:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.refund_order(input)


@app.task(name="shopify.refundOrder", retry=SHOPIFY_RETRY)
async def refund_order(ctx: TaskContext, input: RefundOrderInput) -> RefundResult:
    return await refund_order_impl(ctx, input)
