from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import IssueRef, MoveIssueInput


async def move_issue_impl(
    ctx: TaskContext, input: MoveIssueInput, *, deps: Deps | None = None
) -> IssueRef:
    async with dependencies(deps) as resolved:
        return await resolved.linear.move_issue(input)


@app.task(name="linear.moveIssue", retry=LINEAR_RETRY)
async def move_issue(ctx: TaskContext, input: MoveIssueInput) -> IssueRef:
    return await move_issue_impl(ctx, input)
