from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import PageDTO, UpsertPageInput


async def upsert_page_impl(
    ctx: TaskContext, input: UpsertPageInput, *, deps: Deps | None = None
) -> PageDTO:
    async with dependencies(deps) as resolved:
        return await resolved.notion.upsert_page(input)


@app.task(name="notion.upsertPage", retry=NOTION_RETRY)
async def upsert_page(ctx: TaskContext, input: UpsertPageInput) -> PageDTO:
    return await upsert_page_impl(ctx, input)
