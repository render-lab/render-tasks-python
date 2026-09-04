from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import SearchInput, SearchResultDTO


async def search_impl(
    ctx: TaskContext, input: SearchInput, *, deps: Deps | None = None
) -> list[SearchResultDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.notion.search(input)


@app.task(name="notion.search", retry=NOTION_RETRY)
async def search(ctx: TaskContext, input: SearchInput) -> list[SearchResultDTO]:
    return await search_impl(ctx, input)
