from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import Product, UpdateProductInput


async def update_product_impl(
    ctx: TaskContext, input: UpdateProductInput, *, deps: Deps | None = None
) -> Product:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.update_product(input)


@app.task(name="shopify.updateProduct", retry=SHOPIFY_RETRY)
async def update_product(ctx: TaskContext, input: UpdateProductInput) -> Product:
    return await update_product_impl(ctx, input)
