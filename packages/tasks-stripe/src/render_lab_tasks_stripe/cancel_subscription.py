from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CancelSubscriptionInput, SubscriptionDTO


async def cancel_subscription_impl(
    ctx: TaskContext, input: CancelSubscriptionInput, *, deps: Deps | None = None
) -> SubscriptionDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.cancel_subscription(input)


@app.task(name="stripe.cancelSubscription", retry=STRIPE_RETRY)
async def cancel_subscription(ctx: TaskContext, input: CancelSubscriptionInput) -> SubscriptionDTO:
    return await cancel_subscription_impl(ctx, input)
