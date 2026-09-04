from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import DeleteProjectInput, DeleteProjectResult


async def delete_project_impl(
    ctx: TaskContext, input: DeleteProjectInput, *, deps: Deps | None = None
) -> DeleteProjectResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.delete_project(input)


@app.task(name="render.deleteProject", retry=RENDER_RETRY)
async def delete_project(ctx: TaskContext, input: DeleteProjectInput) -> DeleteProjectResult:
    return await delete_project_impl(ctx, input)
