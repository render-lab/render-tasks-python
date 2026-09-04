from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import IncrInput, IncrResult


async def incr_impl(ctx: TaskContext, input: IncrInput, *, deps: Deps | None = None) -> IncrResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.incr(input)


@app.task(name="kv.incr", retry=KV_RETRY)
async def incr(ctx: TaskContext, input: IncrInput) -> IncrResult:
    return await incr_impl(ctx, input)
