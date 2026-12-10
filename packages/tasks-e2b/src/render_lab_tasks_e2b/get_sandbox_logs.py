from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import GetSandboxLogsInput, GetSandboxLogsResult


async def get_sandbox_logs_impl(
    ctx: TaskContext, input: GetSandboxLogsInput, *, deps: Deps | None = None
) -> GetSandboxLogsResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.get_sandbox_logs(input)


@app.task(name="e2b.getSandboxLogs", retry=E2B_RETRY)
async def get_sandbox_logs(ctx: TaskContext, input: GetSandboxLogsInput) -> GetSandboxLogsResult:
    return await get_sandbox_logs_impl(ctx, input)
