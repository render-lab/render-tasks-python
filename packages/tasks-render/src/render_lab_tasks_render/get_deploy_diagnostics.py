from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import RENDER_RETRY
from .types import DeployDiagnosticsResult, GetDeployDiagnosticsInput


async def get_deploy_diagnostics_impl(
    ctx: TaskContext, input: GetDeployDiagnosticsInput, *, deps: Deps | None = None
) -> DeployDiagnosticsResult:
    async with dependencies(deps) as resolved:
        return await resolved.render.get_deploy_diagnostics(input)


@app.task(name="render.getDeployDiagnostics", retry=RENDER_RETRY)
async def get_deploy_diagnostics(
    ctx: TaskContext, input: GetDeployDiagnosticsInput
) -> DeployDiagnosticsResult:
    return await get_deploy_diagnostics_impl(ctx, input)
