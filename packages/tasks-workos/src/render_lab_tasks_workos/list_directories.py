from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import DirectoryDTO, ListDirectoriesInput, Page


async def list_directories_impl(
    ctx: TaskContext, input: ListDirectoriesInput, *, deps: Deps | None = None
) -> Page[DirectoryDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.workos.list_directories(input)


@app.task(name="workos.listDirectories", retry=WORKOS_RETRY)
async def list_directories(ctx: TaskContext, input: ListDirectoriesInput) -> Page[DirectoryDTO]:
    return await list_directories_impl(ctx, input)
