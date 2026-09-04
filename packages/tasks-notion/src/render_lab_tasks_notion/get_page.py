from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import GetPageInput, PageDTO


async def get_page_impl(
    ctx: TaskContext, input: GetPageInput, *, deps: Deps | None = None
) -> PageDTO:
    async with dependencies(deps) as resolved:
        return await resolved.notion.get_page(input)


@app.task(name="notion.getPage", retry=NOTION_RETRY)
async def get_page(ctx: TaskContext, input: GetPageInput) -> PageDTO:
    return await get_page_impl(ctx, input)
