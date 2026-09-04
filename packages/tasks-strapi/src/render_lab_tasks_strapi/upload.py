from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRAPI_RETRY
from .types import MediaFile, UploadInput


async def upload_impl(
    ctx: TaskContext, input: UploadInput, *, deps: Deps | None = None
) -> list[MediaFile]:
    async with dependencies(deps) as resolved:
        return await resolved.strapi.upload(input)


@app.task(name="strapi.upload", retry=STRAPI_RETRY)
async def upload(ctx: TaskContext, input: UploadInput) -> list[MediaFile]:
    return await upload_impl(ctx, input)
