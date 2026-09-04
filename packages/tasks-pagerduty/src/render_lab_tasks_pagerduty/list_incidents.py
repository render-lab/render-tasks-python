from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import Incident, ListIncidentsInput


async def list_incidents_impl(
    ctx: TaskContext, input: ListIncidentsInput, *, deps: Deps | None = None
) -> list[Incident]:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.list_incidents(input)


@app.task(name="pagerduty.listIncidents", retry=PD_RETRY)
async def list_incidents(ctx: TaskContext, input: ListIncidentsInput) -> list[Incident]:
    return await list_incidents_impl(ctx, input)
