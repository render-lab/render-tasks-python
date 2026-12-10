from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import SandboxIdInput, SandboxLifecycleResult


async def kill_sandbox_impl(
    ctx: TaskContext, input: SandboxIdInput, *, deps: Deps | None = None
) -> SandboxLifecycleResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.kill_sandbox(input)


@app.task(name="e2b.killSandbox", retry=E2B_RETRY)
async def kill_sandbox(ctx: TaskContext, input: SandboxIdInput) -> SandboxLifecycleResult:
    return await kill_sandbox_impl(ctx, input)
