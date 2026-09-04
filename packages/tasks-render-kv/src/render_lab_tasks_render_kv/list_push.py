from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import KV_RETRY
from .types import ListPushInput, ListPushResult


async def list_push_impl(
    ctx: TaskContext, input: ListPushInput, *, deps: Deps | None = None
) -> ListPushResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_kv.list_push(input)


@app.task(name="kv.listPush", retry=KV_RETRY)
async def list_push(ctx: TaskContext, input: ListPushInput) -> ListPushResult:
    return await list_push_impl(ctx, input)
