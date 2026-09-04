from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import DirectoryUserDTO, ListGroupUsersInput, Page


async def list_group_users_impl(
    ctx: TaskContext, input: ListGroupUsersInput, *, deps: Deps | None = None
) -> Page[DirectoryUserDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.workos.list_group_users(input)


@app.task(name="workos.listGroupUsers", retry=WORKOS_RETRY)
async def list_group_users(ctx: TaskContext, input: ListGroupUsersInput) -> Page[DirectoryUserDTO]:
    return await list_group_users_impl(ctx, input)
