from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import DeleteAssetInput, DeleteResult


async def delete_asset_impl(
    ctx: TaskContext, input: DeleteAssetInput, *, deps: Deps | None = None
) -> DeleteResult:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.delete_asset(input)


@app.task(name="sanity.deleteAsset", retry=SANITY_RETRY)
async def delete_asset(ctx: TaskContext, input: DeleteAssetInput) -> DeleteResult:
    return await delete_asset_impl(ctx, input)
