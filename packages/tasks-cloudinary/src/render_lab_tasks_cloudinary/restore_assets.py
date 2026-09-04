from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import RestoreAssetsInput, RestoreAssetsResult


async def restore_assets_impl(
    ctx: TaskContext, input: RestoreAssetsInput, *, deps: Deps | None = None
) -> RestoreAssetsResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.restore_assets(input)


@app.task(name="cloudinary.restoreAssets", retry=CLOUDINARY_SAFE_RETRY)
async def restore_assets(ctx: TaskContext, input: RestoreAssetsInput) -> RestoreAssetsResult:
    return await restore_assets_impl(ctx, input)
