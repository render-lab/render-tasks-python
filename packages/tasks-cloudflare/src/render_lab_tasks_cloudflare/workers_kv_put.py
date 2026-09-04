from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import WorkersKvPutInput, WorkersKvPutResult


async def workers_kv_put_impl(
    ctx: TaskContext, input: WorkersKvPutInput, *, deps: Deps | None = None
) -> WorkersKvPutResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.workers_kv_put(input)


@app.task(name="cloudflare.workersKvPut", retry=CLOUDFLARE_RETRY)
async def workers_kv_put(ctx: TaskContext, input: WorkersKvPutInput) -> WorkersKvPutResult:
    return await workers_kv_put_impl(ctx, input)
