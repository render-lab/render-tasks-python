from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import AddReactionInput, AddReactionResult


async def add_reaction_impl(
    ctx: TaskContext, input: AddReactionInput, *, deps: SlackDeps | None = None
) -> AddReactionResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).add_reaction(input)


@app.task(name="slack.addReaction", retry=SLACK_RETRY)
async def add_reaction(ctx: TaskContext, input: AddReactionInput) -> AddReactionResult:
    return await add_reaction_impl(ctx, input)
