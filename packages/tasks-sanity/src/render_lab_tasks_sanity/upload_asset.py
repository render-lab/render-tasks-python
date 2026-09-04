from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SANITY_RETRY
from .types import AssetDTO, UploadAssetInput


async def upload_asset_impl(
    ctx: TaskContext, input: UploadAssetInput, *, deps: Deps | None = None
) -> AssetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.sanity.upload_asset(input)


@app.task(name="sanity.uploadAsset", retry=SANITY_RETRY)
async def upload_asset(ctx: TaskContext, input: UploadAssetInput) -> AssetDTO:
    return await upload_asset_impl(ctx, input)
