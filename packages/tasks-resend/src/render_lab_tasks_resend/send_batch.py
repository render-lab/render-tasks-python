from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EMAIL_RETRY
from .types import SendBatchInput, SendBatchResult


async def send_batch_impl(
    ctx: TaskContext, input: SendBatchInput, *, deps: Deps | None = None
) -> SendBatchResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.send_batch(input)


@app.task(name="resend.sendBatch", retry=EMAIL_RETRY)
async def send_batch(ctx: TaskContext, input: SendBatchInput) -> SendBatchResult:
    return await send_batch_impl(ctx, input)
