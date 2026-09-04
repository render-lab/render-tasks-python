from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import AssetDTO, PublishAssetInput


async def publish_asset_impl(
    ctx: TaskContext, input: PublishAssetInput, *, deps: Deps | None = None
) -> AssetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.publish_asset(input)


@app.task(name="contentful.publishAsset", retry=CONTENTFUL_NO_RETRY)
async def publish_asset(ctx: TaskContext, input: PublishAssetInput) -> AssetDTO:
    return await publish_asset_impl(ctx, input)
