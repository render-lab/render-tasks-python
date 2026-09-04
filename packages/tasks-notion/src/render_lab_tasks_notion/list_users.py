from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import ListUsersInput, UserDTO


async def list_users_impl(
    ctx: TaskContext, input: ListUsersInput, *, deps: Deps | None = None
) -> list[UserDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.notion.list_users(input)


@app.task(name="notion.listUsers", retry=NOTION_RETRY)
async def list_users(ctx: TaskContext, input: ListUsersInput) -> list[UserDTO]:
    return await list_users_impl(ctx, input)
