from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import Incident, SnoozeInput


async def snooze_impl(
    ctx: TaskContext, input: SnoozeInput, *, deps: Deps | None = None
) -> Incident:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.snooze(input)


@app.task(name="pagerduty.snooze", retry=PD_RETRY)
async def snooze(ctx: TaskContext, input: SnoozeInput) -> Incident:
    return await snooze_impl(ctx, input)
