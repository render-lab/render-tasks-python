from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaComment, ListCommentsInput


async def list_comments_impl(
    ctx: TaskContext, input: ListCommentsInput, *, deps: Deps | None = None
) -> list[FigmaComment]:
    async with dependencies(deps) as resolved:
        return await resolved.figma.list_comments(input)


@app.task(name="figma.listComments", retry=FIGMA_RETRY)
async def list_comments(ctx: TaskContext, input: ListCommentsInput) -> list[FigmaComment]:
    return await list_comments_impl(ctx, input)
