from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_IDEMPOTENT_WRITE_RETRY
from .types import CreateWebsetInput, WebsetDTO


async def create_webset_impl(
    ctx: TaskContext, input: CreateWebsetInput, *, deps: Deps | None = None
) -> WebsetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.exa.create_webset(input)


@app.task(name="exa.createWebset", retry=EXA_IDEMPOTENT_WRITE_RETRY)
async def create_webset(ctx: TaskContext, input: CreateWebsetInput) -> WebsetDTO:
    return await create_webset_impl(ctx, input)
