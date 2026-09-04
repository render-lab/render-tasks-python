from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import GetProductInput, Product


async def get_product_impl(
    ctx: TaskContext, input: GetProductInput, *, deps: Deps | None = None
) -> Product:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.get_product(input)


@app.task(name="shopify.getProduct", retry=SHOPIFY_RETRY)
async def get_product(ctx: TaskContext, input: GetProductInput) -> Product:
    return await get_product_impl(ctx, input)
