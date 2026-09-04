from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaComment, PostCommentInput


async def post_comment_impl(
    ctx: TaskContext, input: PostCommentInput, *, deps: Deps | None = None
) -> FigmaComment:
    async with dependencies(deps) as resolved:
        return await resolved.figma.post_comment(input)


@app.task(name="figma.postComment", retry=FIGMA_RETRY)
async def post_comment(ctx: TaskContext, input: PostCommentInput) -> FigmaComment:
    return await post_comment_impl(ctx, input)
