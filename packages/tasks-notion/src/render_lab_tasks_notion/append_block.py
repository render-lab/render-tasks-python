from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_NO_RETRY
from .types import AppendBlockInput, AppendBlockResult


async def append_block_impl(
    ctx: TaskContext, input: AppendBlockInput, *, deps: Deps | None = None
) -> AppendBlockResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.append_block(input)


@app.task(name="notion.appendBlock", retry=NOTION_NO_RETRY)
async def append_block(ctx: TaskContext, input: AppendBlockInput) -> AppendBlockResult:
    return await append_block_impl(ctx, input)
