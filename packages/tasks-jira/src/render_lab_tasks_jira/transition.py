from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import TransitionInput, TransitionResult


async def transition_impl(
    ctx: TaskContext, input: TransitionInput, *, deps: Deps | None = None
) -> TransitionResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.transition(input)


@app.task(name="jira.transition", retry=JIRA_RETRY)
async def transition(ctx: TaskContext, input: TransitionInput) -> TransitionResult:
    return await transition_impl(ctx, input)
