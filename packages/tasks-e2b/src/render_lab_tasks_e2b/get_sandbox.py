from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import SandboxDTO, SandboxIdInput


async def get_sandbox_impl(
    ctx: TaskContext, input: SandboxIdInput, *, deps: Deps | None = None
) -> SandboxDTO:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.get_sandbox(input)


@app.task(name="e2b.getSandbox", retry=NO_RETRY)
async def get_sandbox(ctx: TaskContext, input: SandboxIdInput) -> SandboxDTO:
    return await get_sandbox_impl(ctx, input)
