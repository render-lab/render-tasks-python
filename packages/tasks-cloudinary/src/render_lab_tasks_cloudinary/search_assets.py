from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import SearchAssetsInput, SearchAssetsResult


async def search_assets_impl(
    ctx: TaskContext, input: SearchAssetsInput, *, deps: Deps | None = None
) -> SearchAssetsResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.search_assets(input)


@app.task(name="cloudinary.searchAssets", retry=CLOUDINARY_SAFE_RETRY)
async def search_assets(ctx: TaskContext, input: SearchAssetsInput) -> SearchAssetsResult:
    return await search_assets_impl(ctx, input)
