from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CreatePaymentIntentInput, PaymentIntentDTO


async def create_payment_intent_impl(
    ctx: TaskContext, input: CreatePaymentIntentInput, *, deps: Deps | None = None
) -> PaymentIntentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.create_payment_intent(input)


@app.task(name="stripe.createPaymentIntent", retry=STRIPE_RETRY)
async def create_payment_intent(
    ctx: TaskContext, input: CreatePaymentIntentInput
) -> PaymentIntentDTO:
    return await create_payment_intent_impl(ctx, input)
