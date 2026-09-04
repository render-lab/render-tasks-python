from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import CommentInput, CommentResult


async def comment_impl(
    ctx: TaskContext, input: CommentInput, *, deps: Deps | None = None
) -> CommentResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.comment(input)


@app.task(name="jira.comment", retry=JIRA_RETRY)
async def comment(ctx: TaskContext, input: CommentInput) -> CommentResult:
    return await comment_impl(ctx, input)
