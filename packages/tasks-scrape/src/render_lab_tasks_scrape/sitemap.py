from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import FetchInput, SitemapResult


async def sitemap_impl(
    ctx: TaskContext, input: FetchInput, *, deps: Deps | None = None
) -> SitemapResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.sitemap(input)


@app.task(name="scrape.sitemap", retry=SCRAPE_RETRY)
async def sitemap(ctx: TaskContext, input: FetchInput) -> SitemapResult:
    return await sitemap_impl(ctx, input)
