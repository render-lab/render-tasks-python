from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import CommentInput, CommentResult


async def comment_on_issue_impl(
    ctx: TaskContext, input: CommentInput, *, deps: Deps | None = None
) -> CommentResult:
    async with dependencies(deps) as resolved:
        return await resolved.linear.comment_on_issue(input)


@app.task(name="linear.commentOnIssue", retry=LINEAR_RETRY)
async def comment_on_issue(ctx: TaskContext, input: CommentInput) -> CommentResult:
    return await comment_on_issue_impl(ctx, input)
