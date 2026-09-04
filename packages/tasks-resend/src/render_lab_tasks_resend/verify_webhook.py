from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import VerifyWebhookInput, VerifyWebhookResult


async def verify_webhook_impl(
    ctx: TaskContext, input: VerifyWebhookInput, *, deps: Deps | None = None
) -> VerifyWebhookResult:
    async with dependencies(deps) as resolved:
        return await resolved.resend.verify_webhook(input)


@app.task(name="resend.verifyWebhook", retry=NO_RETRY)
async def verify_webhook(ctx: TaskContext, input: VerifyWebhookInput) -> VerifyWebhookResult:
    return await verify_webhook_impl(ctx, input)
