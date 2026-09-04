from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import CreateTaskInput, CreateTaskResult


async def create_task_impl(
    ctx: TaskContext, input: CreateTaskInput, *, deps: Deps | None = None
) -> CreateTaskResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.create_task(input)


@app.task(name="hubspot.createTask", retry=HUBSPOT_RETRY)
async def create_task(ctx: TaskContext, input: CreateTaskInput) -> CreateTaskResult:
    return await create_task_impl(ctx, input)
