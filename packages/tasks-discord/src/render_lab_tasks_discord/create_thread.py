from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import CreateThreadInput, ThreadRef


async def create_thread_impl(
    ctx: TaskContext, input: CreateThreadInput, *, deps: Deps | None = None
) -> ThreadRef:
    async with dependencies(deps) as resolved:
        return await resolved.discord.create_thread(input)


@app.task(name="discord.createThread", retry=DISCORD_RETRY)
async def create_thread(ctx: TaskContext, input: CreateThreadInput) -> ThreadRef:
    return await create_thread_impl(ctx, input)
