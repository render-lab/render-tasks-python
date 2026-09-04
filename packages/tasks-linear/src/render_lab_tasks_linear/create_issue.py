from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import CreateIssueInput, IssueRef


async def create_issue_impl(
    ctx: TaskContext, input: CreateIssueInput, *, deps: Deps | None = None
) -> IssueRef:
    async with dependencies(deps) as resolved:
        return await resolved.linear.create_issue(input)


@app.task(name="linear.createIssue", retry=LINEAR_RETRY)
async def create_issue(ctx: TaskContext, input: CreateIssueInput) -> IssueRef:
    return await create_issue_impl(ctx, input)
