from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import GetServiceInput, ServiceDTO


async def get_service_impl(
    ctx: TaskContext, input: GetServiceInput, *, deps: Deps | None = None
) -> ServiceDTO:
    async with dependencies(deps) as resolved:
        return await resolved.render.get_service(input)


@app.task(name="render.getService", retry=RENDER_RETRY)
async def get_service(ctx: TaskContext, input: GetServiceInput) -> ServiceDTO:
    return await get_service_impl(ctx, input)
