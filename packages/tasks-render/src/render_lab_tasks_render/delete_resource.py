from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import DeleteResourceInput, DeleteResourceResult


async def delete_resource_impl(
    ctx: TaskContext, input: DeleteResourceInput, *, deps: Deps | None = None
) -> DeleteResourceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.delete_resource(input)


@app.task(name="render.deleteResource", retry=RENDER_RETRY)
async def delete_resource(ctx: TaskContext, input: DeleteResourceInput) -> DeleteResourceResult:
    return await delete_resource_impl(ctx, input)
