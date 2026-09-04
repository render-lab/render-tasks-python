from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import ListRangeInput, ListRangeResult


async def list_range_impl(
    ctx: TaskContext, input: ListRangeInput, *, deps: Deps | None = None
) -> ListRangeResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.list_range(input)


@app.task(name="kv.listRange", retry=KV_RETRY)
async def list_range(ctx: TaskContext, input: ListRangeInput) -> ListRangeResult:
    return await list_range_impl(ctx, input)
