from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CustomerDTO, GetCustomerInput


async def get_customer_impl(
    ctx: TaskContext, input: GetCustomerInput, *, deps: Deps | None = None
) -> CustomerDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.get_customer(input)


@app.task(name="stripe.getCustomer", retry=STRIPE_RETRY)
async def get_customer(ctx: TaskContext, input: GetCustomerInput) -> CustomerDTO:
    return await get_customer_impl(ctx, input)
