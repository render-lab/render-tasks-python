from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import AssetDTO, CreateAssetInput


async def create_asset_impl(
    ctx: TaskContext, input: CreateAssetInput, *, deps: Deps | None = None
) -> AssetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.create_asset(input)


@app.task(name="contentful.createAsset", retry=CONTENTFUL_NO_RETRY)
async def create_asset(ctx: TaskContext, input: CreateAssetInput) -> AssetDTO:
    return await create_asset_impl(ctx, input)
