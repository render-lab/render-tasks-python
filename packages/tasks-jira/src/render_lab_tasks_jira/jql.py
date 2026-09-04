from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import JiraIssue, JqlInput


async def jql_impl(
    ctx: TaskContext, input: JqlInput, *, deps: Deps | None = None
) -> list[JiraIssue]:
    async with dependencies(deps) as resolved:
        return await resolved.jira.jql(input)


@app.task(name="jira.jql", retry=JIRA_RETRY)
async def jql(ctx: TaskContext, input: JqlInput) -> list[JiraIssue]:
    return await jql_impl(ctx, input)
