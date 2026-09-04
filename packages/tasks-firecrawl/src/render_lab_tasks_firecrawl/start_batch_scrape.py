from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_TRIGGER_RETRY
from .types import FirecrawlJobRef, StartBatchScrapeInput


async def start_batch_scrape_impl(
    ctx: TaskContext, input: StartBatchScrapeInput, *, deps: Deps | None = None
) -> FirecrawlJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.start_batch_scrape(input)


@app.task(name="firecrawl.startBatchScrape", retry=FIRECRAWL_TRIGGER_RETRY)
async def start_batch_scrape(ctx: TaskContext, input: StartBatchScrapeInput) -> FirecrawlJobRef:
    return await start_batch_scrape_impl(ctx, input)
