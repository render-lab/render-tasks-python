from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import ExtractInput, ExtractResult


async def extract_impl(
    ctx: TaskContext, input: ExtractInput, *, deps: Deps | None = None
) -> ExtractResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.extract(input)


@app.task(name="scrape.extract", retry=NO_RETRY)
async def extract(ctx: TaskContext, input: ExtractInput) -> ExtractResult:
    return await extract_impl(ctx, input)
