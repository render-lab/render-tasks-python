from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import ListBlocksInput, ListBlocksResult


async def list_blocks_impl(
    ctx: TaskContext, input: ListBlocksInput, *, deps: Deps | None = None
) -> ListBlocksResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.list_blocks(input)


@app.task(name="notion.listBlocks", retry=NOTION_RETRY)
async def list_blocks(ctx: TaskContext, input: ListBlocksInput) -> ListBlocksResult:
    return await list_blocks_impl(ctx, input)
