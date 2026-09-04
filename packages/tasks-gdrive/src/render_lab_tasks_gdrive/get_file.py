from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import DriveFile, GetFileInput


async def get_file_impl(
    ctx: TaskContext, input: GetFileInput, *, deps: Deps | None = None
) -> DriveFile:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.get_file(input)


@app.task(name="gdrive.getFile", retry=GDRIVE_RETRY)
async def get_file(ctx: TaskContext, input: GetFileInput) -> DriveFile:
    return await get_file_impl(ctx, input)
