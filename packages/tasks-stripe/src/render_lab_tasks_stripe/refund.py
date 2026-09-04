from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import RefundInput, RefundResult


async def refund_impl(
    ctx: TaskContext, input: RefundInput, *, deps: Deps | None = None
) -> RefundResult:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.refund(input)


@app.task(name="stripe.refund", retry=STRIPE_RETRY)
async def refund(ctx: TaskContext, input: RefundInput) -> RefundResult:
    return await refund_impl(ctx, input)
