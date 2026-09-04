from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import DirectoryUserDTO, ListDirectoryUsersInput, Page


async def list_directory_users_impl(
    ctx: TaskContext, input: ListDirectoryUsersInput, *, deps: Deps | None = None
) -> Page[DirectoryUserDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.workos.list_directory_users(input)


@app.task(name="workos.listDirectoryUsers", retry=WORKOS_RETRY)
async def list_directory_users(
    ctx: TaskContext, input: ListDirectoryUsersInput
) -> Page[DirectoryUserDTO]:
    return await list_directory_users_impl(ctx, input)
