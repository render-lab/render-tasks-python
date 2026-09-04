from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import PurgeCacheInput, PurgeCacheResult


async def purge_cache_impl(
    ctx: TaskContext, input: PurgeCacheInput, *, deps: Deps | None = None
) -> PurgeCacheResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.purge_cache(input)


@app.task(name="cloudflare.purgeCache", retry=CLOUDFLARE_RETRY)
async def purge_cache(ctx: TaskContext, input: PurgeCacheInput) -> PurgeCacheResult:
    return await purge_cache_impl(ctx, input)
