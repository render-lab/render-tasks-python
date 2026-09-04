from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import GetMonitorInput, MonitorDTO


async def get_monitor_impl(
    ctx: TaskContext, input: GetMonitorInput, *, deps: Deps | None = None
) -> MonitorDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.get_monitor(input)


@app.task(name="datadog.getMonitor", retry=DATADOG_RETRY)
async def get_monitor(ctx: TaskContext, input: GetMonitorInput) -> MonitorDTO:
    return await get_monitor_impl(ctx, input)
