from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import ListCommentsInput, ListCommentsResult


async def list_comments_impl(
    ctx: TaskContext, input: ListCommentsInput, *, deps: Deps | None = None
) -> ListCommentsResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.list_comments(input)


@app.task(name="notion.listComments", retry=NOTION_RETRY)
async def list_comments(ctx: TaskContext, input: ListCommentsInput) -> ListCommentsResult:
    return await list_comments_impl(ctx, input)
