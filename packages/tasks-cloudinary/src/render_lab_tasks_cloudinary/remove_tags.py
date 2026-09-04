from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import RemoveTagsInput, TagAssetsResult


async def remove_tags_impl(
    ctx: TaskContext, input: RemoveTagsInput, *, deps: Deps | None = None
) -> TagAssetsResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.remove_tags(input)


@app.task(name="cloudinary.removeTags", retry=CLOUDINARY_SAFE_RETRY)
async def remove_tags(ctx: TaskContext, input: RemoveTagsInput) -> TagAssetsResult:
    return await remove_tags_impl(ctx, input)
