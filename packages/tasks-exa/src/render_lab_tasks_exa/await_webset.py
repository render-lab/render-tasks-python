from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_AWAIT_RETRY
from .types import AwaitWebsetInput, WebsetDTO


async def await_webset_impl(
    ctx: TaskContext, input: AwaitWebsetInput, *, deps: Deps | None = None
) -> WebsetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.exa.await_webset(input)


@app.task(name="exa.awaitWebset", retry=EXA_AWAIT_RETRY)
async def await_webset(ctx: TaskContext, input: AwaitWebsetInput) -> WebsetDTO:
    return await await_webset_impl(ctx, input)
