from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import Customer, GetCustomerInput


async def get_customer_impl(
    ctx: TaskContext, input: GetCustomerInput, *, deps: Deps | None = None
) -> Customer:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.get_customer(input)


@app.task(name="shopify.getCustomer", retry=SHOPIFY_RETRY)
async def get_customer(ctx: TaskContext, input: GetCustomerInput) -> Customer:
    return await get_customer_impl(ctx, input)
