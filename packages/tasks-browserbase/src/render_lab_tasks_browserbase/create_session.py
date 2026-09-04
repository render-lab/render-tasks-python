from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_CONVERGENT_RETRY
from .types import CreateSessionInput, CreateSessionResult


async def create_session_impl(
    ctx: TaskContext, input: CreateSessionInput, *, deps: Deps | None = None
) -> CreateSessionResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.create_session(input)


@app.task(name="browserbase.createSession", retry=BROWSERBASE_CONVERGENT_RETRY)
async def create_session(ctx: TaskContext, input: CreateSessionInput) -> CreateSessionResult:
    return await create_session_impl(ctx, input)
