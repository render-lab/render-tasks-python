from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import GetIssueInput, IssueDetail


async def get_issue_impl(
    ctx: TaskContext, input: GetIssueInput, *, deps: Deps | None = None
) -> IssueDetail:
    async with dependencies(deps) as resolved:
        return await resolved.linear.get_issue(input)


@app.task(name="linear.getIssue", retry=LINEAR_RETRY)
async def get_issue(ctx: TaskContext, input: GetIssueInput) -> IssueDetail:
    return await get_issue_impl(ctx, input)
