from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import IncidentDTO, UpdateIncidentInput


async def update_incident_impl(
    ctx: TaskContext, input: UpdateIncidentInput, *, deps: Deps | None = None
) -> IncidentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.update_incident(input)


@app.task(name="datadog.updateIncident", retry=DATADOG_RETRY)
async def update_incident(ctx: TaskContext, input: UpdateIncidentInput) -> IncidentDTO:
    return await update_incident_impl(ctx, input)
