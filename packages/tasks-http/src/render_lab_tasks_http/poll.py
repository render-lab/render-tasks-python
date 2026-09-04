from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POLL_RETRY
from .types import PollInput, PollResult


async def poll_impl(ctx: TaskContext, input: PollInput, *, deps: Deps | None = None) -> PollResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.poll(input)


@app.task(name="http.poll", retry=POLL_RETRY)
async def poll(ctx: TaskContext, input: PollInput) -> PollResult:
    return await poll_impl(ctx, input)
