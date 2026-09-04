from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_READ_RETRY
from .types import VerifyWebhookInput, VerifyWebhookResult


async def verify_webhook_impl(
    ctx: TaskContext, input: VerifyWebhookInput, *, deps: Deps | None = None
) -> VerifyWebhookResult:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.verify_webhook(input)


@app.task(name="twilio.verifyWebhook", retry=TWILIO_READ_RETRY)
async def verify_webhook(ctx: TaskContext, input: VerifyWebhookInput) -> VerifyWebhookResult:
    return await verify_webhook_impl(ctx, input)
