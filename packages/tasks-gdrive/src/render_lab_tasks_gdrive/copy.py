from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import CopyInput, DriveFile


async def copy_impl(ctx: TaskContext, input: CopyInput, *, deps: Deps | None = None) -> DriveFile:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.copy(input)


@app.task(name="gdrive.copy", retry=GDRIVE_RETRY)
async def copy(ctx: TaskContext, input: CopyInput) -> DriveFile:
    return await copy_impl(ctx, input)
