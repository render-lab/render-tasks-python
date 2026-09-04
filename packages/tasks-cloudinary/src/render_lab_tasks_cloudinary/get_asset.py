from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import AssetResult, GetAssetInput


async def get_asset_impl(
    ctx: TaskContext, input: GetAssetInput, *, deps: Deps | None = None
) -> AssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.get_asset(input)


@app.task(name="cloudinary.getAsset", retry=CLOUDINARY_SAFE_RETRY)
async def get_asset(ctx: TaskContext, input: GetAssetInput) -> AssetResult:
    return await get_asset_impl(ctx, input)
