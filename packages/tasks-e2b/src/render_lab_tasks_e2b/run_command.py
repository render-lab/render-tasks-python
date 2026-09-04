from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import RunCommandInput, RunCommandResult


async def run_command_impl(
    ctx: TaskContext, input: RunCommandInput, *, deps: Deps | None = None
) -> RunCommandResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.run_command(input)


@app.task(name="e2b.runCommand", retry=NO_RETRY)
async def run_command(ctx: TaskContext, input: RunCommandInput) -> RunCommandResult:
    return await run_command_impl(ctx, input)
