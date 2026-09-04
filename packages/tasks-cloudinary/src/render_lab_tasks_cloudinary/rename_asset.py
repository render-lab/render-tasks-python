from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import RenameAssetInput, RenameAssetResult


async def rename_asset_impl(
    ctx: TaskContext, input: RenameAssetInput, *, deps: Deps | None = None
) -> RenameAssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.rename_asset(input)


@app.task(name="cloudinary.renameAsset", retry=CLOUDINARY_SAFE_RETRY)
async def rename_asset(ctx: TaskContext, input: RenameAssetInput) -> RenameAssetResult:
    return await rename_asset_impl(ctx, input)
