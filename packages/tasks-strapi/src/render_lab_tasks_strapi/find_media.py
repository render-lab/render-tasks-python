from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import FindMediaInput, MediaFile


async def find_media_impl(
    ctx: TaskContext, input: FindMediaInput, *, deps: Deps | None = None
) -> list[MediaFile]:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.find_media(input)


@app.task(name="strapi.findMedia", retry=STRAPI_RETRY)
async def find_media(ctx: TaskContext, input: FindMediaInput) -> list[MediaFile]:
    return await find_media_impl(ctx, input)
