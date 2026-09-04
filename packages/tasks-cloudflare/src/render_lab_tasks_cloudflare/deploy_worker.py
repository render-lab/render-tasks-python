from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import DeployWorkerInput, DeployWorkerResult


async def deploy_worker_impl(
    ctx: TaskContext, input: DeployWorkerInput, *, deps: Deps | None = None
) -> DeployWorkerResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.deploy_worker(input)


@app.task(name="cloudflare.deployWorker", retry=CLOUDFLARE_RETRY)
async def deploy_worker(ctx: TaskContext, input: DeployWorkerInput) -> DeployWorkerResult:
    return await deploy_worker_impl(ctx, input)
