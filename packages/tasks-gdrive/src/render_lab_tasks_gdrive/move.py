from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import DriveFile, MoveInput


async def move_impl(ctx: TaskContext, input: MoveInput, *, deps: Deps | None = None) -> DriveFile:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.move(input)


@app.task(name="gdrive.move", retry=GDRIVE_RETRY)
async def move(ctx: TaskContext, input: MoveInput) -> DriveFile:
    return await move_impl(ctx, input)
