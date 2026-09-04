from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import GetInput, GetResult


async def get_impl(ctx: TaskContext, input: GetInput, *, deps: Deps | None = None) -> GetResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.get(input)


@app.task(name="kv.get", retry=KV_RETRY)
async def get(ctx: TaskContext, input: GetInput) -> GetResult:
    return await get_impl(ctx, input)
