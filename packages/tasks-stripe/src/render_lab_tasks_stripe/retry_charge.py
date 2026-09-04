from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import RetryChargeInput, RetryChargeResult


async def retry_charge_impl(
    ctx: TaskContext, input: RetryChargeInput, *, deps: Deps | None = None
) -> RetryChargeResult:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.retry_charge(input)


@app.task(name="stripe.retryCharge", retry=STRIPE_RETRY)
async def retry_charge(ctx: TaskContext, input: RetryChargeInput) -> RetryChargeResult:
    return await retry_charge_impl(ctx, input)
