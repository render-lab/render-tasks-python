from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PROVISION_RETRY
from .types import CreatePrivateServiceInput, CreatePrivateServiceResult


async def create_private_service_impl(
    ctx: TaskContext, input: CreatePrivateServiceInput, *, deps: Deps | None = None
) -> CreatePrivateServiceResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.create_private_service(input)


@app.task(name="render.createPrivateService", retry=PROVISION_RETRY)
async def create_private_service(
    ctx: TaskContext, input: CreatePrivateServiceInput
) -> CreatePrivateServiceResult:
    return await create_private_service_impl(ctx, input)
