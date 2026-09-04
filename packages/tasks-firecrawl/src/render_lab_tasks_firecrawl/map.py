from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_RETRY
from .types import MapInput, MapResult


async def map_impl(ctx: TaskContext, input: MapInput, *, deps: Deps | None = None) -> MapResult:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.map(input)


@app.task(name="firecrawl.map", retry=FIRECRAWL_RETRY)
async def map(ctx: TaskContext, input: MapInput) -> MapResult:
    return await map_impl(ctx, input)
