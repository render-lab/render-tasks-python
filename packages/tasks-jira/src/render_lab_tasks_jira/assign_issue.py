from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import AssignIssueInput, AssignIssueResult


async def assign_issue_impl(
    ctx: TaskContext, input: AssignIssueInput, *, deps: Deps | None = None
) -> AssignIssueResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.assign_issue(input)


@app.task(name="jira.assignIssue", retry=JIRA_RETRY)
async def assign_issue(ctx: TaskContext, input: AssignIssueInput) -> AssignIssueResult:
    return await assign_issue_impl(ctx, input)
