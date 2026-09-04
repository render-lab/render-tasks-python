from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import VerifyWebhookInput, WebhookEventDTO


async def verify_webhook_impl(
    ctx: TaskContext, input: VerifyWebhookInput, *, deps: Deps | None = None
) -> WebhookEventDTO:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.verify_webhook(input)


@app.task(name="stripe.verifyWebhook", retry=STRIPE_RETRY)
async def verify_webhook(ctx: TaskContext, input: VerifyWebhookInput) -> WebhookEventDTO:
    return await verify_webhook_impl(ctx, input)
