from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CheckoutSessionDTO, CreateCheckoutSessionInput


async def create_checkout_session_impl(
    ctx: TaskContext, input: CreateCheckoutSessionInput, *, deps: Deps | None = None
) -> CheckoutSessionDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.create_checkout_session(input)


@app.task(name="stripe.createCheckoutSession", retry=STRIPE_RETRY)
async def create_checkout_session(
    ctx: TaskContext, input: CreateCheckoutSessionInput
) -> CheckoutSessionDTO:
    return await create_checkout_session_impl(ctx, input)
