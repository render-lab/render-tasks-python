from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_CREATE_RETRY
from .types import CreateWebsetMonitorInput, WebsetMonitorDTO


async def create_webset_monitor_impl(
    ctx: TaskContext, input: CreateWebsetMonitorInput, *, deps: Deps | None = None
) -> WebsetMonitorDTO:
    async with dependencies(deps) as resolved:
        return await resolved.exa.create_webset_monitor(input)


@app.task(name="exa.createWebsetMonitor", retry=EXA_CREATE_RETRY)
async def create_webset_monitor(
    ctx: TaskContext, input: CreateWebsetMonitorInput
) -> WebsetMonitorDTO:
    return await create_webset_monitor_impl(ctx, input)
