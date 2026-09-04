from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_CANCEL_RETRY
from .types import CancelJobInput, CancelJobResult


async def cancel_crawl_impl(
    ctx: TaskContext, input: CancelJobInput, *, deps: Deps | None = None
) -> CancelJobResult:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.cancel_crawl(input)


@app.task(name="firecrawl.cancelCrawl", retry=FIRECRAWL_CANCEL_RETRY)
async def cancel_crawl(ctx: TaskContext, input: CancelJobInput) -> CancelJobResult:
    return await cancel_crawl_impl(ctx, input)
