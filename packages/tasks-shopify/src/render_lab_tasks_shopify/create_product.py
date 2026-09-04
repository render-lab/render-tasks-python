from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import CreateProductInput, Product


async def create_product_impl(
    ctx: TaskContext, input: CreateProductInput, *, deps: Deps | None = None
) -> Product:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.create_product(input)


@app.task(name="shopify.createProduct", retry=SHOPIFY_RETRY)
async def create_product(ctx: TaskContext, input: CreateProductInput) -> Product:
    return await create_product_impl(ctx, input)
