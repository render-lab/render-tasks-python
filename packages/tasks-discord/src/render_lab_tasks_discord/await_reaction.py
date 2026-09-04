from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import AWAIT_REACTION_RETRY
from .types import AwaitReactionInput, AwaitReactionResult


async def await_reaction_impl(
    ctx: TaskContext, input: AwaitReactionInput, *, deps: Deps | None = None
) -> AwaitReactionResult:
    async with dependencies(deps) as resolved:
        return await resolved.discord.await_reaction(input)


@app.task(name="discord.awaitReaction", retry=AWAIT_REACTION_RETRY)
async def await_reaction(ctx: TaskContext, input: AwaitReactionInput) -> AwaitReactionResult:
    return await await_reaction_impl(ctx, input)
