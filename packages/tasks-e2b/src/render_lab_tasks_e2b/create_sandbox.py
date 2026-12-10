from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import CreateSandboxInput, CreateSandboxResult


async def create_sandbox_impl(
    ctx: TaskContext, input: CreateSandboxInput, *, deps: Deps | None = None
) -> CreateSandboxResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.create_sandbox(input)


@app.task(name="e2b.createSandbox", retry=E2B_RETRY)
async def create_sandbox(ctx: TaskContext, input: CreateSandboxInput) -> CreateSandboxResult:
    return await create_sandbox_impl(ctx, input)
