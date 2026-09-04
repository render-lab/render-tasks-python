from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import RunCodeInput, RunCodeResult


async def run_code_impl(
    ctx: TaskContext, input: RunCodeInput, *, deps: Deps | None = None
) -> RunCodeResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.run_code(input)


@app.task(name="e2b.runCode", retry=NO_RETRY)
async def run_code(ctx: TaskContext, input: RunCodeInput) -> RunCodeResult:
    return await run_code_impl(ctx, input)
