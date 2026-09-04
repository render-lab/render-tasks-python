from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import AssignIncidentInput, Incident


async def assign_incident_impl(
    ctx: TaskContext, input: AssignIncidentInput, *, deps: Deps | None = None
) -> Incident:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.assign_incident(input)


@app.task(name="pagerduty.assignIncident", retry=PD_RETRY)
async def assign_incident(ctx: TaskContext, input: AssignIncidentInput) -> Incident:
    return await assign_incident_impl(ctx, input)
