from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_AWAIT_RETRY
from .types import AwaitJobInput, FirecrawlJobState


async def await_crawl_impl(
    ctx: TaskContext, input: AwaitJobInput, *, deps: Deps | None = None
) -> FirecrawlJobState:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.await_crawl(input)


@app.task(name="firecrawl.awaitCrawl", retry=FIRECRAWL_AWAIT_RETRY)
async def await_crawl(ctx: TaskContext, input: AwaitJobInput) -> FirecrawlJobState:
    return await await_crawl_impl(ctx, input)
