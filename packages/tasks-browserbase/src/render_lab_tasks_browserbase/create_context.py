from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_NO_RETRY
from .types import CreateContextInput, CreateContextResult


async def create_context_impl(
    ctx: TaskContext, input: CreateContextInput, *, deps: Deps | None = None
) -> CreateContextResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.create_context(input)


@app.task(name="browserbase.createContext", retry=BROWSERBASE_NO_RETRY)
async def create_context(ctx: TaskContext, input: CreateContextInput) -> CreateContextResult:
    return await create_context_impl(ctx, input)
