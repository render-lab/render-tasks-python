from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import CommentInput, CommentResult


async def comment_impl(
    ctx: TaskContext, input: CommentInput, *, deps: Deps | None = None
) -> CommentResult:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.comment(input)


@app.task(name="gitlab.comment", retry=GITLAB_RETRY)
async def comment(ctx: TaskContext, input: CommentInput) -> CommentResult:
    return await comment_impl(ctx, input)
