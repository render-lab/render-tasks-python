from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import ListProductsInput, Product


async def list_products_impl(
    ctx: TaskContext, input: ListProductsInput, *, deps: Deps | None = None
) -> list[Product]:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.list_products(input)


@app.task(name="shopify.listProducts", retry=SHOPIFY_RETRY)
async def list_products(ctx: TaskContext, input: ListProductsInput) -> list[Product]:
    return await list_products_impl(ctx, input)
