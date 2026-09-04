from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import CreateFolderInput, DriveFile


async def create_folder_impl(
    ctx: TaskContext, input: CreateFolderInput, *, deps: Deps | None = None
) -> DriveFile:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.create_folder(input)


@app.task(name="gdrive.createFolder", retry=GDRIVE_RETRY)
async def create_folder(ctx: TaskContext, input: CreateFolderInput) -> DriveFile:
    return await create_folder_impl(ctx, input)
