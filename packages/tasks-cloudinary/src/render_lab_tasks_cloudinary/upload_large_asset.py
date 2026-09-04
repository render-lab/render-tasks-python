from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import AssetResult, UploadLargeAssetInput


async def upload_large_asset_impl(
    ctx: TaskContext, input: UploadLargeAssetInput, *, deps: Deps | None = None
) -> AssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.upload_large_asset(input)


@app.task(name="cloudinary.uploadLargeAsset", retry=CLOUDINARY_SAFE_RETRY)
async def upload_large_asset(ctx: TaskContext, input: UploadLargeAssetInput) -> AssetResult:
    return await upload_large_asset_impl(ctx, input)
