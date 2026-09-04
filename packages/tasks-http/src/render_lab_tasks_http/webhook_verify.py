from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NO_RETRY
from .types import WebhookVerifyInput, WebhookVerifyResult


async def webhook_verify_impl(
    ctx: TaskContext, input: WebhookVerifyInput, *, deps: Deps | None = None
) -> WebhookVerifyResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.webhook_verify(input)


@app.task(name="http.webhookVerify", retry=NO_RETRY)
async def webhook_verify(ctx: TaskContext, input: WebhookVerifyInput) -> WebhookVerifyResult:
    return await webhook_verify_impl(ctx, input)
