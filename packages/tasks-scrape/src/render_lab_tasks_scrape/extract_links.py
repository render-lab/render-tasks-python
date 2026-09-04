from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import FetchInput, LinksResult


async def extract_links_impl(
    ctx: TaskContext, input: FetchInput, *, deps: Deps | None = None
) -> LinksResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.extract_links(input)


@app.task(name="scrape.extractLinks", retry=SCRAPE_RETRY)
async def extract_links(ctx: TaskContext, input: FetchInput) -> LinksResult:
    return await extract_links_impl(ctx, input)
