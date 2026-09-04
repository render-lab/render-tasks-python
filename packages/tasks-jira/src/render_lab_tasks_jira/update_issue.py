from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import UpdateIssueInput, UpdateIssueResult


async def update_issue_impl(
    ctx: TaskContext, input: UpdateIssueInput, *, deps: Deps | None = None
) -> UpdateIssueResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.update_issue(input)


@app.task(name="jira.updateIssue", retry=JIRA_RETRY)
async def update_issue(ctx: TaskContext, input: UpdateIssueInput) -> UpdateIssueResult:
    return await update_issue_impl(ctx, input)
