from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import DriveFile, SearchInput


async def search_impl(
    ctx: TaskContext, input: SearchInput, *, deps: Deps | None = None
) -> list[DriveFile]:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.search(input)


@app.task(name="gdrive.search", retry=GDRIVE_RETRY)
async def search(ctx: TaskContext, input: SearchInput) -> list[DriveFile]:
    return await search_impl(ctx, input)
