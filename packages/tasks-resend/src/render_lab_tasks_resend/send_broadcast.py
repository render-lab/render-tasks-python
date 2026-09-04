from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import BroadcastResult, SendBroadcastInput


async def send_broadcast_impl(
    ctx: TaskContext, input: SendBroadcastInput, *, deps: Deps | None = None
) -> BroadcastResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.send_broadcast(input)


@app.task(name="resend.sendBroadcast", retry=EMAIL_RETRY)
async def send_broadcast(ctx: TaskContext, input: SendBroadcastInput) -> BroadcastResult:
    return await send_broadcast_impl(ctx, input)
