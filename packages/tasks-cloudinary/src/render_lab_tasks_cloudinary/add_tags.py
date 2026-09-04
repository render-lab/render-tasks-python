from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_SAFE_RETRY
from .types import AddTagsInput, TagAssetsResult


async def add_tags_impl(
    ctx: TaskContext, input: AddTagsInput, *, deps: Deps | None = None
) -> TagAssetsResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.add_tags(input)


@app.task(name="cloudinary.addTags", retry=CLOUDINARY_SAFE_RETRY)
async def add_tags(ctx: TaskContext, input: AddTagsInput) -> TagAssetsResult:
    return await add_tags_impl(ctx, input)
