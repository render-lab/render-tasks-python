from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_NO_RETRY
from .types import ScheduledChangeDTO, ScheduleFlagChangeInput


async def schedule_flag_change_impl(
    ctx: TaskContext, input: ScheduleFlagChangeInput, *, deps: Deps | None = None
) -> ScheduledChangeDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.schedule_flag_change(input)


@app.task(name="launchdarkly.scheduleFlagChange", retry=LAUNCHDARKLY_NO_RETRY)
async def schedule_flag_change(
    ctx: TaskContext, input: ScheduleFlagChangeInput
) -> ScheduledChangeDTO:
    return await schedule_flag_change_impl(ctx, input)
