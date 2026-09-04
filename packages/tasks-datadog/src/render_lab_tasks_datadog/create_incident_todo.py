from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DATADOG_NO_RETRY
from .types import CreateIncidentTodoInput, IncidentTodoDTO


async def create_incident_todo_impl(
    ctx: TaskContext, input: CreateIncidentTodoInput, *, deps: Deps | None = None
) -> IncidentTodoDTO:
    async with dependencies(deps) as resolved:
        return await resolved.datadog.create_incident_todo(input)


@app.task(name="datadog.createIncidentTodo", retry=DATADOG_NO_RETRY)
async def create_incident_todo(ctx: TaskContext, input: CreateIncidentTodoInput) -> IncidentTodoDTO:
    return await create_incident_todo_impl(ctx, input)
