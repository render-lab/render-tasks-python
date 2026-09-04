from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import CreateWebhookMessageInput, CreateWebhookMessageResult


async def create_webhook_message_impl(
    ctx: TaskContext, input: CreateWebhookMessageInput, *, deps: Deps | None = None
) -> CreateWebhookMessageResult:
    async with dependencies(deps) as resolved:
        return await resolved.discord.create_webhook_message(input)


@app.task(name="discord.createWebhookMessage", retry=DISCORD_RETRY)
async def create_webhook_message(
    ctx: TaskContext, input: CreateWebhookMessageInput
) -> CreateWebhookMessageResult:
    return await create_webhook_message_impl(ctx, input)
