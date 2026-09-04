from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import AssetResult, UploadAssetInput


async def upload_asset_impl(
    ctx: TaskContext, input: UploadAssetInput, *, deps: Deps | None = None
) -> AssetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.upload_asset(input)


@app.task(name="cloudinary.uploadAsset", retry=CLOUDINARY_SAFE_RETRY)
async def upload_asset(ctx: TaskContext, input: UploadAssetInput) -> AssetResult:
    return await upload_asset_impl(ctx, input)
