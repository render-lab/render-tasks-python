from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import MessageRef, PostMessageInput


async def post_message_impl(
    ctx: TaskContext, input: PostMessageInput, *, deps: Deps | None = None
) -> MessageRef:
    async with dependencies(deps) as resolved:
        return await resolved.discord.post_message(input)


@app.task(name="discord.postMessage", retry=DISCORD_RETRY)
async def post_message(ctx: TaskContext, input: PostMessageInput) -> MessageRef:
    return await post_message_impl(ctx, input)
