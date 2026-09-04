from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import AWAIT_RETRY
from .types import AwaitReactionInput, ReactionResult


async def await_reaction_impl(
    ctx: TaskContext, input: AwaitReactionInput, *, deps: SlackDeps | None = None
) -> ReactionResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).await_reaction(input)


@app.task(name="slack.awaitReaction", retry=AWAIT_RETRY)
async def await_reaction(ctx: TaskContext, input: AwaitReactionInput) -> ReactionResult:
    return await await_reaction_impl(ctx, input)
