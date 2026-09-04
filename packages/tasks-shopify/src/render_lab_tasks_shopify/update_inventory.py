from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SHOPIFY_RETRY
from .types import UpdateInventoryInput, UpdateInventoryResult


async def update_inventory_impl(
    ctx: TaskContext, input: UpdateInventoryInput, *, deps: Deps | None = None
) -> UpdateInventoryResult:
    async with dependencies(deps) as resolved:
        return await resolved.shopify.update_inventory(input)


@app.task(name="shopify.updateInventory", retry=SHOPIFY_RETRY)
async def update_inventory(ctx: TaskContext, input: UpdateInventoryInput) -> UpdateInventoryResult:
    return await update_inventory_impl(ctx, input)
