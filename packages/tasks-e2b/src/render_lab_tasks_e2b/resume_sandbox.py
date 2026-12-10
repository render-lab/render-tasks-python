from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import SandboxIdInput, SandboxLifecycleResult


async def resume_sandbox_impl(
    ctx: TaskContext, input: SandboxIdInput, *, deps: Deps | None = None
) -> SandboxLifecycleResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.resume_sandbox(input)


@app.task(name="e2b.resumeSandbox", retry=E2B_RETRY)
async def resume_sandbox(ctx: TaskContext, input: SandboxIdInput) -> SandboxLifecycleResult:
    return await resume_sandbox_impl(ctx, input)
