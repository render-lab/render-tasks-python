from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import CreateProjectInput, CreateProjectResult


async def create_project_impl(
    ctx: TaskContext, input: CreateProjectInput, *, deps: Deps | None = None
) -> CreateProjectResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.create_project(input)


@app.task(name="render.createProject", retry=RENDER_RETRY)
async def create_project(ctx: TaskContext, input: CreateProjectInput) -> CreateProjectResult:
    return await create_project_impl(ctx, input)
