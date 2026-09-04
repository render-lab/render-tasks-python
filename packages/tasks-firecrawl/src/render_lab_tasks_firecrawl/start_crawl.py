from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_TRIGGER_RETRY
from .types import FirecrawlJobRef, StartCrawlInput


async def start_crawl_impl(
    ctx: TaskContext, input: StartCrawlInput, *, deps: Deps | None = None
) -> FirecrawlJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.start_crawl(input)


@app.task(name="firecrawl.startCrawl", retry=FIRECRAWL_TRIGGER_RETRY)
async def start_crawl(ctx: TaskContext, input: StartCrawlInput) -> FirecrawlJobRef:
    return await start_crawl_impl(ctx, input)
