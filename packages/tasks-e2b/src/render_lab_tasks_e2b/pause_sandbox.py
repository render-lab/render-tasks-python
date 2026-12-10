from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import PauseSandboxInput, SandboxLifecycleResult


async def pause_sandbox_impl(
    ctx: TaskContext, input: PauseSandboxInput, *, deps: Deps | None = None
) -> SandboxLifecycleResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.pause_sandbox(input)


@app.task(name="e2b.pauseSandbox", retry=E2B_RETRY)
async def pause_sandbox(ctx: TaskContext, input: PauseSandboxInput) -> SandboxLifecycleResult:
    return await pause_sandbox_impl(ctx, input)
