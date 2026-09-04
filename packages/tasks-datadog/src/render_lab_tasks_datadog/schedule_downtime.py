from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_NO_RETRY
from .types import DowntimeDTO, ScheduleDowntimeInput


async def schedule_downtime_impl(
    ctx: TaskContext, input: ScheduleDowntimeInput, *, deps: Deps | None = None
) -> DowntimeDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.schedule_downtime(input)


@app.task(name="datadog.scheduleDowntime", retry=DATADOG_NO_RETRY)
async def schedule_downtime(ctx: TaskContext, input: ScheduleDowntimeInput) -> DowntimeDTO:
    return await schedule_downtime_impl(ctx, input)
