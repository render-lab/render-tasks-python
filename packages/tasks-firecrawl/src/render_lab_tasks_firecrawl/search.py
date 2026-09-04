from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_RETRY
from .types import SearchInput, SearchResult


async def search_impl(
    ctx: TaskContext, input: SearchInput, *, deps: Deps | None = None
) -> SearchResult:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.search(input)


@app.task(name="firecrawl.search", retry=FIRECRAWL_RETRY)
async def search(ctx: TaskContext, input: SearchInput) -> SearchResult:
    return await search_impl(ctx, input)
