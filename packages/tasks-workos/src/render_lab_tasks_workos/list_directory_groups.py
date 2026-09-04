from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import DirectoryGroupDTO, ListDirectoryGroupsInput, Page


async def list_directory_groups_impl(
    ctx: TaskContext, input: ListDirectoryGroupsInput, *, deps: Deps | None = None
) -> Page[DirectoryGroupDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.workos.list_directory_groups(input)


@app.task(name="workos.listDirectoryGroups", retry=WORKOS_RETRY)
async def list_directory_groups(
    ctx: TaskContext, input: ListDirectoryGroupsInput
) -> Page[DirectoryGroupDTO]:
    return await list_directory_groups_impl(ctx, input)
