from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import LockInput, LockResult


async def lock_impl(ctx: TaskContext, input: LockInput, *, deps: Deps | None = None) -> LockResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.lock(input)


@app.task(name="kv.lock", retry=KV_RETRY)
async def lock(ctx: TaskContext, input: LockInput) -> LockResult:
    return await lock_impl(ctx, input)
