from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_RETRY
from .types import AssetCollection, GetAssetsInput


async def get_assets_impl(
    ctx: TaskContext, input: GetAssetsInput, *, deps: Deps | None = None
) -> AssetCollection:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.get_assets(input)


@app.task(name="contentful.getAssets", retry=CONTENTFUL_RETRY)
async def get_assets(ctx: TaskContext, input: GetAssetsInput) -> AssetCollection:
    return await get_assets_impl(ctx, input)
