from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import AssetResult, UpdateAssetInput


async def update_asset_impl(
    ctx: TaskContext, input: UpdateAssetInput, *, deps: Deps | None = None
) -> AssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.update_asset(input)


@app.task(name="cloudinary.updateAsset", retry=CLOUDINARY_SAFE_RETRY)
async def update_asset(ctx: TaskContext, input: UpdateAssetInput) -> AssetResult:
    return await update_asset_impl(ctx, input)
