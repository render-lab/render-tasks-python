from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_RETRY
from .types import ScrapeInput, ScrapeResult


async def scrape_impl(
    ctx: TaskContext, input: ScrapeInput, *, deps: Deps | None = None
) -> ScrapeResult:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.scrape(input)


@app.task(name="firecrawl.scrape", retry=FIRECRAWL_RETRY)
async def scrape(ctx: TaskContext, input: ScrapeInput) -> ScrapeResult:
    return await scrape_impl(ctx, input)
