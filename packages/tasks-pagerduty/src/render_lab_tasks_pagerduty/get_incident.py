from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import GetIncidentInput, Incident


async def get_incident_impl(
    ctx: TaskContext, input: GetIncidentInput, *, deps: Deps | None = None
) -> Incident:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.get_incident(input)


@app.task(name="pagerduty.getIncident", retry=PD_RETRY)
async def get_incident(ctx: TaskContext, input: GetIncidentInput) -> Incident:
    return await get_incident_impl(ctx, input)
