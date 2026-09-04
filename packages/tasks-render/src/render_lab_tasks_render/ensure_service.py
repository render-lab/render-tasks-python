from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import EnsureServiceResult, ProvisionServiceInput


async def ensure_service_impl(
    ctx: TaskContext, input: ProvisionServiceInput, *, deps: Deps | None = None
) -> EnsureServiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.ensure_service(input)


@app.task(name="render.ensureService", retry=RENDER_RETRY)
async def ensure_service(ctx: TaskContext, input: ProvisionServiceInput) -> EnsureServiceResult:
    return await ensure_service_impl(ctx, input)
