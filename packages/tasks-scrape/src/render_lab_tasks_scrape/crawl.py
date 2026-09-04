from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import CrawlInput, CrawlResult


async def crawl_impl(
    ctx: TaskContext, input: CrawlInput, *, deps: Deps | None = None
) -> CrawlResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.crawl(input)


@app.task(name="scrape.crawl", retry=SCRAPE_RETRY)
async def crawl(ctx: TaskContext, input: CrawlInput) -> CrawlResult:
    return await crawl_impl(ctx, input)
