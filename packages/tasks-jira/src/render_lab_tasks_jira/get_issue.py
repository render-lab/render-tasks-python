from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import GetIssueInput, JiraIssueDetail


async def get_issue_impl(
    ctx: TaskContext, input: GetIssueInput, *, deps: Deps | None = None
) -> JiraIssueDetail:
    async with dependencies(deps) as resolved:
        return await resolved.jira.get_issue(input)


@app.task(name="jira.getIssue", retry=JIRA_RETRY)
async def get_issue(ctx: TaskContext, input: GetIssueInput) -> JiraIssueDetail:
    return await get_issue_impl(ctx, input)
