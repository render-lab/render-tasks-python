from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_CANCEL_RETRY
from .types import CancelWebsetInput, CancelWebsetResult


async def cancel_webset_impl(
    ctx: TaskContext, input: CancelWebsetInput, *, deps: Deps | None = None
) -> CancelWebsetResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.cancel_webset(input)


@app.task(name="exa.cancelWebset", retry=EXA_CANCEL_RETRY)
async def cancel_webset(ctx: TaskContext, input: CancelWebsetInput) -> CancelWebsetResult:
    return await cancel_webset_impl(ctx, input)
