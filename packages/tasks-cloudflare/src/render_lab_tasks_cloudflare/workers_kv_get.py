from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDFLARE_RETRY
from .types import WorkersKvGetInput, WorkersKvGetResult


async def workers_kv_get_impl(
    ctx: TaskContext, input: WorkersKvGetInput, *, deps: Deps | None = None
) -> WorkersKvGetResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudflare.workers_kv_get(input)


@app.task(name="cloudflare.workersKvGet", retry=CLOUDFLARE_RETRY)
async def workers_kv_get(ctx: TaskContext, input: WorkersKvGetInput) -> WorkersKvGetResult:
    return await workers_kv_get_impl(ctx, input)
