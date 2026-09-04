from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GCAL_RETRY
from .types import RespondInput, RespondResult


async def respond_impl(
    ctx: TaskContext, input: RespondInput, *, deps: Deps | None = None
) -> RespondResult:
    async with dependencies(deps) as resolved:
        return await resolved.gcal.respond(input)


@app.task(name="gcal.respond", retry=GCAL_RETRY)
async def respond(ctx: TaskContext, input: RespondInput) -> RespondResult:
    return await respond_impl(ctx, input)
