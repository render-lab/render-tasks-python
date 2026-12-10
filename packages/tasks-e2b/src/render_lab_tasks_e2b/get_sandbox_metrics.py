from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import GetSandboxMetricsInput, GetSandboxMetricsResult


async def get_sandbox_metrics_impl(
    ctx: TaskContext, input: GetSandboxMetricsInput, *, deps: Deps | None = None
) -> GetSandboxMetricsResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.get_sandbox_metrics(input)


@app.task(name="e2b.getSandboxMetrics", retry=E2B_RETRY)
async def get_sandbox_metrics(
    ctx: TaskContext, input: GetSandboxMetricsInput
) -> GetSandboxMetricsResult:
    return await get_sandbox_metrics_impl(ctx, input)
