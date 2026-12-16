from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_NO_RETRY
from .types import TriggerDeployInput, TriggerDeployResult


async def trigger_deploy_impl(
    ctx: TaskContext, input: TriggerDeployInput, *, deps: Deps | None = None
) -> TriggerDeployResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.trigger_deploy(input)


@app.task(name="render.triggerDeploy", retry=RENDER_NO_RETRY)
async def trigger_deploy(ctx: TaskContext, input: TriggerDeployInput) -> TriggerDeployResult:
    return await trigger_deploy_impl(ctx, input)
