from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import BroadcastResult, CreateBroadcastInput


async def create_broadcast_impl(
    ctx: TaskContext, input: CreateBroadcastInput, *, deps: Deps | None = None
) -> BroadcastResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.create_broadcast(input)


@app.task(name="resend.createBroadcast", retry=EMAIL_RETRY)
async def create_broadcast(ctx: TaskContext, input: CreateBroadcastInput) -> BroadcastResult:
    return await create_broadcast_impl(ctx, input)
