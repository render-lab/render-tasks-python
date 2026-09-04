from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import DISCORD_RETRY
from .types import AddReactionInput, AddReactionResult


async def add_reaction_impl(
    ctx: TaskContext, input: AddReactionInput, *, deps: Deps | None = None
) -> AddReactionResult:
    async with dependencies(deps) as resolved:
        return await resolved.discord.add_reaction(input)


@app.task(name="discord.addReaction", retry=DISCORD_RETRY)
async def add_reaction(ctx: TaskContext, input: AddReactionInput) -> AddReactionResult:
    return await add_reaction_impl(ctx, input)
