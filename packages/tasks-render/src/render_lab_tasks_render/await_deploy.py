from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import AWAIT_DEPLOY_RETRY
from .types import AwaitDeployInput, AwaitDeployResult


async def await_deploy_impl(
    ctx: TaskContext, input: AwaitDeployInput, *, deps: Deps | None = None
) -> AwaitDeployResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.await_deploy(input)


@app.task(name="render.awaitDeploy", retry=AWAIT_DEPLOY_RETRY)
async def await_deploy(ctx: TaskContext, input: AwaitDeployInput) -> AwaitDeployResult:
    return await await_deploy_impl(ctx, input)
