from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import DeleteAssetInput, DeleteAssetResult


async def delete_asset_impl(
    ctx: TaskContext, input: DeleteAssetInput, *, deps: Deps | None = None
) -> DeleteAssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.delete_asset(input)


@app.task(name="cloudinary.deleteAsset", retry=CLOUDINARY_SAFE_RETRY)
async def delete_asset(ctx: TaskContext, input: DeleteAssetInput) -> DeleteAssetResult:
    return await delete_asset_impl(ctx, input)
