from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import Customer, SearchCustomersInput


async def search_customers_impl(
    ctx: TaskContext, input: SearchCustomersInput, *, deps: Deps | None = None
) -> list[Customer]:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.search_customers(input)


@app.task(name="shopify.searchCustomers", retry=SHOPIFY_RETRY)
async def search_customers(ctx: TaskContext, input: SearchCustomersInput) -> list[Customer]:
    return await search_customers_impl(ctx, input)
