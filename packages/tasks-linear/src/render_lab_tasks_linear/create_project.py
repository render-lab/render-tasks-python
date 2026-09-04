from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import CreateProjectInput, ProjectRef


async def create_project_impl(
    ctx: TaskContext, input: CreateProjectInput, *, deps: Deps | None = None
) -> ProjectRef:
    async with dependencies(deps) as resolved:
        return await resolved.linear.create_project(input)


@app.task(name="linear.createProject", retry=LINEAR_RETRY)
async def create_project(ctx: TaskContext, input: CreateProjectInput) -> ProjectRef:
    return await create_project_impl(ctx, input)
