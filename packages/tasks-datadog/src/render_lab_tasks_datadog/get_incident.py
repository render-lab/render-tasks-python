from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import GetIncidentInput, IncidentDTO


async def get_incident_impl(
    ctx: TaskContext, input: GetIncidentInput, *, deps: Deps | None = None
) -> IncidentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.get_incident(input)


@app.task(name="datadog.getIncident", retry=DATADOG_RETRY)
async def get_incident(ctx: TaskContext, input: GetIncidentInput) -> IncidentDTO:
    return await get_incident_impl(ctx, input)
