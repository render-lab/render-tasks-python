from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import EventResult, TriggerInput


async def trigger_impl(
    ctx: TaskContext, input: TriggerInput, *, deps: Deps | None = None
) -> EventResult:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.trigger(input)


@app.task(name="pagerduty.trigger", retry=PD_RETRY)
async def trigger(ctx: TaskContext, input: TriggerInput) -> EventResult:
    return await trigger_impl(ctx, input)
