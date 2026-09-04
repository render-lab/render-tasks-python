from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import DiscordMessage, ListMessagesInput


async def list_messages_impl(
    ctx: TaskContext, input: ListMessagesInput, *, deps: Deps | None = None
) -> list[DiscordMessage]:
    async with dependencies(deps) as resolved:
        return await resolved.discord.list_messages(input)


@app.task(name="discord.listMessages", retry=DISCORD_RETRY)
async def list_messages(ctx: TaskContext, input: ListMessagesInput) -> list[DiscordMessage]:
    return await list_messages_impl(ctx, input)
