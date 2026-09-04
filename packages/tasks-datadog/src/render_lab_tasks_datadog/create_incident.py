from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_NO_RETRY
from .types import CreateIncidentInput, IncidentDTO


async def create_incident_impl(
    ctx: TaskContext, input: CreateIncidentInput, *, deps: Deps | None = None
) -> IncidentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.create_incident(input)


@app.task(name="datadog.createIncident", retry=DATADOG_NO_RETRY)
async def create_incident(ctx: TaskContext, input: CreateIncidentInput) -> IncidentDTO:
    return await create_incident_impl(ctx, input)
