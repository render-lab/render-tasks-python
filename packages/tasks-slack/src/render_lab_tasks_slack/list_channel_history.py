from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import SLACK_RETRY
from .types import ChannelMessage, ListChannelHistoryInput


async def list_channel_history_impl(
    ctx: TaskContext, input: ListChannelHistoryInput, *, deps: SlackDeps | None = None
) -> list[ChannelMessage]:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).list_channel_history(input)


@app.task(name="slack.listChannelHistory", retry=SLACK_RETRY)
async def list_channel_history(
    ctx: TaskContext, input: ListChannelHistoryInput
) -> list[ChannelMessage]:
    return await list_channel_history_impl(ctx, input)
