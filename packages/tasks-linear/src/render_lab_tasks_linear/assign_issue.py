from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import AssignIssueInput, IssueDetail


async def assign_issue_impl(
    ctx: TaskContext, input: AssignIssueInput, *, deps: Deps | None = None
) -> IssueDetail:
    async with dependencies(deps) as resolved:
        return await resolved.linear.assign_issue(input)


@app.task(name="linear.assignIssue", retry=LINEAR_RETRY)
async def assign_issue(ctx: TaskContext, input: AssignIssueInput) -> IssueDetail:
    return await assign_issue_impl(ctx, input)
