from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import JiraTransition, ListTransitionsInput


async def list_transitions_impl(
    ctx: TaskContext, input: ListTransitionsInput, *, deps: Deps | None = None
) -> list[JiraTransition]:
    async with dependencies(deps) as resolved:
        return await resolved.jira.list_transitions(input)


@app.task(name="jira.listTransitions", retry=JIRA_RETRY)
async def list_transitions(ctx: TaskContext, input: ListTransitionsInput) -> list[JiraTransition]:
    return await list_transitions_impl(ctx, input)
