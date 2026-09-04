from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_NO_RETRY
from .types import CommentDTO, CreateCommentInput


async def create_comment_impl(
    ctx: TaskContext, input: CreateCommentInput, *, deps: Deps | None = None
) -> CommentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.notion.create_comment(input)


@app.task(name="notion.createComment", retry=NOTION_NO_RETRY)
async def create_comment(ctx: TaskContext, input: CreateCommentInput) -> CommentDTO:
    return await create_comment_impl(ctx, input)
