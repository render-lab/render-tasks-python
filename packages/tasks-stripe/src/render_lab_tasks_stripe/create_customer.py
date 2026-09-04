from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import CreateCustomerInput, CustomerDTO


async def create_customer_impl(
    ctx: TaskContext, input: CreateCustomerInput, *, deps: Deps | None = None
) -> CustomerDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.create_customer(input)


@app.task(name="stripe.createCustomer", retry=STRIPE_RETRY)
async def create_customer(ctx: TaskContext, input: CreateCustomerInput) -> CustomerDTO:
    return await create_customer_impl(ctx, input)
