from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_READ_RETRY
from .types import SessionDTO, SessionIdInput


async def get_session_impl(
    ctx: TaskContext, input: SessionIdInput, *, deps: Deps | None = None
) -> SessionDTO:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.get_session(input)


@app.task(name="browserbase.getSession", retry=BROWSERBASE_READ_RETRY)
async def get_session(ctx: TaskContext, input: SessionIdInput) -> SessionDTO:
    return await get_session_impl(ctx, input)
