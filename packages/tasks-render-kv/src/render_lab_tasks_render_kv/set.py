from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import SetInput, SetResult


async def set_impl(ctx: TaskContext, input: SetInput, *, deps: Deps | None = None) -> SetResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.set(input)


@app.task(name="kv.set", retry=KV_RETRY)
async def set(ctx: TaskContext, input: SetInput) -> SetResult:
    return await set_impl(ctx, input)
