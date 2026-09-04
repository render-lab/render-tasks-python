from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_CANCEL_RETRY
from .types import DeleteWebsetInput, DeleteWebsetResult


async def delete_webset_impl(
    ctx: TaskContext, input: DeleteWebsetInput, *, deps: Deps | None = None
) -> DeleteWebsetResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.delete_webset(input)


@app.task(name="exa.deleteWebset", retry=EXA_CANCEL_RETRY)
async def delete_webset(ctx: TaskContext, input: DeleteWebsetInput) -> DeleteWebsetResult:
    return await delete_webset_impl(ctx, input)
