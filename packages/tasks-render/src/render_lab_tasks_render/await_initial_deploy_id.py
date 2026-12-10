"""Read the first available deploy ID after a service creation returns no ID."""

from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PROVISION_RETRY
from .types import GetServiceInput


async def await_initial_deploy_id_impl(
    ctx: TaskContext, input: GetServiceInput, *, deps: Deps | None = None
) -> str:
    async with dependencies(deps) as resolved:
        deploy_id = await resolved.render.get_latest_deploy_id(input["serviceId"])
    if not deploy_id:
        raise ValueError(f'Service "{input["serviceId"]}" still deploying (no deploy yet)')
    return deploy_id


@app.task(name="render.awaitInitialDeployId", retry=PROVISION_RETRY)
async def await_initial_deploy_id(ctx: TaskContext, input: GetServiceInput) -> str:
    return await await_initial_deploy_id_impl(ctx, input)
