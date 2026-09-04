from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import MonitorDTO, SearchMonitorsInput


async def search_monitors_impl(
    ctx: TaskContext, input: SearchMonitorsInput, *, deps: Deps | None = None
) -> list[MonitorDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.search_monitors(input)


@app.task(name="datadog.searchMonitors", retry=DATADOG_RETRY)
async def search_monitors(ctx: TaskContext, input: SearchMonitorsInput) -> list[MonitorDTO]:
    return await search_monitors_impl(ctx, input)
