from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_CONVERGENT_RETRY
from .types import CloseSessionResult, SessionIdInput


async def close_session_impl(
    ctx: TaskContext, input: SessionIdInput, *, deps: Deps | None = None
) -> CloseSessionResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.close_session(input)


@app.task(name="browserbase.closeSession", retry=BROWSERBASE_CONVERGENT_RETRY)
async def close_session(ctx: TaskContext, input: SessionIdInput) -> CloseSessionResult:
    return await close_session_impl(ctx, input)
