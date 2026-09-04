from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import AckInput, EventResult


async def acknowledge_impl(
    ctx: TaskContext, input: AckInput, *, deps: Deps | None = None
) -> EventResult:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.acknowledge(input)


@app.task(name="pagerduty.acknowledge", retry=PD_RETRY)
async def acknowledge(ctx: TaskContext, input: AckInput) -> EventResult:
    return await acknowledge_impl(ctx, input)
