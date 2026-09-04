from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import DeleteMediaInput, MediaFile


async def delete_media_impl(
    ctx: TaskContext, input: DeleteMediaInput, *, deps: Deps | None = None
) -> MediaFile:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.delete_media(input)


@app.task(name="strapi.deleteMedia", retry=STRAPI_RETRY)
async def delete_media(ctx: TaskContext, input: DeleteMediaInput) -> MediaFile:
    return await delete_media_impl(ctx, input)
