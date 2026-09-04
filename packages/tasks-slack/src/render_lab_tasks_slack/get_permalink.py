from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import GetPermalinkInput, PermalinkResult


async def get_permalink_impl(
    ctx: TaskContext, input: GetPermalinkInput, *, deps: SlackDeps | None = None
) -> PermalinkResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).get_permalink(input)


@app.task(name="slack.getPermalink", retry=SLACK_RETRY)
async def get_permalink(ctx: TaskContext, input: GetPermalinkInput) -> PermalinkResult:
    return await get_permalink_impl(ctx, input)
