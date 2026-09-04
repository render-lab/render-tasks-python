from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_NO_RETRY
from .types import AssetResult, ReplaceAssetInput


async def replace_asset_impl(
    ctx: TaskContext, input: ReplaceAssetInput, *, deps: Deps | None = None
) -> AssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.replace_asset(input)


@app.task(name="cloudinary.replaceAsset", retry=CLOUDINARY_NO_RETRY)
async def replace_asset(ctx: TaskContext, input: ReplaceAssetInput) -> AssetResult:
    return await replace_asset_impl(ctx, input)
