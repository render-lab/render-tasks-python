from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import WORKOS_AWAIT_RETRY
from .types import AwaitEventInput, AwaitEventResult


async def await_event_impl(
    ctx: TaskContext, input: AwaitEventInput, *, deps: Deps | None = None
) -> AwaitEventResult:
    async with dependencies(deps) as resolved:
        return await resolved.workos.await_event(input)


@app.task(name="workos.awaitEvent", retry=WORKOS_AWAIT_RETRY)
async def await_event(ctx: TaskContext, input: AwaitEventInput) -> AwaitEventResult:
    return await await_event_impl(ctx, input)
