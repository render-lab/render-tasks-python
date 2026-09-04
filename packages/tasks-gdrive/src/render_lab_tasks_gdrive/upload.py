from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import UploadInput, UploadResult


async def upload_impl(
    ctx: TaskContext, input: UploadInput, *, deps: Deps | None = None
) -> UploadResult:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.upload(input)


@app.task(name="gdrive.upload", retry=GDRIVE_RETRY)
async def upload(ctx: TaskContext, input: UploadInput) -> UploadResult:
    return await upload_impl(ctx, input)
