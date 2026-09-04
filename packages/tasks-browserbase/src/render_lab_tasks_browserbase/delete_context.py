from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_CONVERGENT_RETRY
from .types import DeleteContextInput, DeleteContextResult


async def delete_context_impl(
    ctx: TaskContext, input: DeleteContextInput, *, deps: Deps | None = None
) -> DeleteContextResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.delete_context(input)


@app.task(name="browserbase.deleteContext", retry=BROWSERBASE_CONVERGENT_RETRY)
async def delete_context(ctx: TaskContext, input: DeleteContextInput) -> DeleteContextResult:
    return await delete_context_impl(ctx, input)
