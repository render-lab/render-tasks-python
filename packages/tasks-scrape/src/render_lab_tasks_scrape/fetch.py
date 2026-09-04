from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import FetchInput, FetchResult


async def fetch_impl(
    ctx: TaskContext, input: FetchInput, *, deps: Deps | None = None
) -> FetchResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.fetch(input)


@app.task(name="scrape.fetch", retry=SCRAPE_RETRY)
async def fetch(ctx: TaskContext, input: FetchInput) -> FetchResult:
    return await fetch_impl(ctx, input)
