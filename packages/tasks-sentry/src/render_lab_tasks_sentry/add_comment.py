from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SENTRY_RETRY
from .types import AddCommentInput, CommentResult


async def add_comment_impl(
    ctx: TaskContext, input: AddCommentInput, *, deps: Deps | None = None
) -> CommentResult:
    async with dependencies(deps) as resolved:
        return await resolved.sentry.add_comment(input)


@app.task(name="sentry.addComment", retry=SENTRY_RETRY)
async def add_comment(ctx: TaskContext, input: AddCommentInput) -> CommentResult:
    return await add_comment_impl(ctx, input)
