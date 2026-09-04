from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import ScaleServiceInput, ScaleServiceResult


async def scale_service_impl(
    ctx: TaskContext, input: ScaleServiceInput, *, deps: Deps | None = None
) -> ScaleServiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.scale_service(input)


@app.task(name="render.scaleService", retry=RENDER_RETRY)
async def scale_service(ctx: TaskContext, input: ScaleServiceInput) -> ScaleServiceResult:
    return await scale_service_impl(ctx, input)
