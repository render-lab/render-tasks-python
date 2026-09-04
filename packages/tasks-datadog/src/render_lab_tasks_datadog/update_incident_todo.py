from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_RETRY
from .types import IncidentTodoDTO, UpdateIncidentTodoInput


async def update_incident_todo_impl(
    ctx: TaskContext, input: UpdateIncidentTodoInput, *, deps: Deps | None = None
) -> IncidentTodoDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.update_incident_todo(input)


@app.task(name="datadog.updateIncidentTodo", retry=DATADOG_RETRY)
async def update_incident_todo(ctx: TaskContext, input: UpdateIncidentTodoInput) -> IncidentTodoDTO:
    return await update_incident_todo_impl(ctx, input)
