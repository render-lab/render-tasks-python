from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import UnlockInput, UnlockResult


async def unlock_impl(
    ctx: TaskContext, input: UnlockInput, *, deps: Deps | None = None
) -> UnlockResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.unlock(input)


@app.task(name="kv.unlock", retry=KV_RETRY)
async def unlock(ctx: TaskContext, input: UnlockInput) -> UnlockResult:
    return await unlock_impl(ctx, input)
