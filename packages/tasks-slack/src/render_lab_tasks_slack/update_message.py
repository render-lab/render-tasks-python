from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import ThreadRef, UpdateMessageInput


async def update_message_impl(
    ctx: TaskContext, input: UpdateMessageInput, *, deps: SlackDeps | None = None
) -> ThreadRef:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).update_message(input)


@app.task(name="slack.updateMessage", retry=SLACK_RETRY)
async def update_message(ctx: TaskContext, input: UpdateMessageInput) -> ThreadRef:
    return await update_message_impl(ctx, input)
