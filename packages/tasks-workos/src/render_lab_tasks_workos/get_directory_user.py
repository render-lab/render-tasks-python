from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_RETRY
from .types import DirectoryUserDTO, GetDirectoryUserInput


async def get_directory_user_impl(
    ctx: TaskContext, input: GetDirectoryUserInput, *, deps: Deps | None = None
) -> DirectoryUserDTO:
    async with dependencies(deps) as resolved:
        return await resolved.workos.get_directory_user(input)


@app.task(name="workos.getDirectoryUser", retry=WORKOS_RETRY)
async def get_directory_user(ctx: TaskContext, input: GetDirectoryUserInput) -> DirectoryUserDTO:
    return await get_directory_user_impl(ctx, input)
