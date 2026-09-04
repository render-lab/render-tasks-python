from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import ListSubscriptionsInput, SubscriptionDTO


async def list_subscriptions_impl(
    ctx: TaskContext, input: ListSubscriptionsInput, *, deps: Deps | None = None
) -> list[SubscriptionDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.list_subscriptions(input)


@app.task(name="stripe.listSubscriptions", retry=STRIPE_RETRY)
async def list_subscriptions(
    ctx: TaskContext, input: ListSubscriptionsInput
) -> list[SubscriptionDTO]:
    return await list_subscriptions_impl(ctx, input)
