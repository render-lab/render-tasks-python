from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import SuspendServiceInput, SuspendServiceResult


async def suspend_service_impl(
    ctx: TaskContext, input: SuspendServiceInput, *, deps: Deps | None = None
) -> SuspendServiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.suspend_service(input)


@app.task(name="render.suspendService", retry=RENDER_RETRY)
async def suspend_service(ctx: TaskContext, input: SuspendServiceInput) -> SuspendServiceResult:
    return await suspend_service_impl(ctx, input)
