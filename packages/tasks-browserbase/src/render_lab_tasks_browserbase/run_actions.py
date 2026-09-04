from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_NO_RETRY
from .types import RunActionsInput, RunActionsResult


async def run_actions_impl(
    ctx: TaskContext, input: RunActionsInput, *, deps: Deps | None = None
) -> RunActionsResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.run_actions(input)


@app.task(name="browserbase.runActions", retry=BROWSERBASE_NO_RETRY)
async def run_actions(ctx: TaskContext, input: RunActionsInput) -> RunActionsResult:
    return await run_actions_impl(ctx, input)
