from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import EditMessageInput, EditMessageResult


async def edit_message_impl(
    ctx: TaskContext, input: EditMessageInput, *, deps: Deps | None = None
) -> EditMessageResult:
    async with dependencies(deps) as resolved:
        return await resolved.discord.edit_message(input)


@app.task(name="discord.editMessage", retry=DISCORD_RETRY)
async def edit_message(ctx: TaskContext, input: EditMessageInput) -> EditMessageResult:
    return await edit_message_impl(ctx, input)
