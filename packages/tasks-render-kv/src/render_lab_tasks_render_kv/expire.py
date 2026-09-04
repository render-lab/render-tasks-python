from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import ExpireInput, ExpireResult


async def expire_impl(
    ctx: TaskContext, input: ExpireInput, *, deps: Deps | None = None
) -> ExpireResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.expire(input)


@app.task(name="kv.expire", retry=KV_RETRY)
async def expire(ctx: TaskContext, input: ExpireInput) -> ExpireResult:
    return await expire_impl(ctx, input)
