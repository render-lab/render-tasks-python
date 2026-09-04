from render import TaskContext

from ._app import app
from .client import SlackDeps, require_web, slack_dependencies
from .retry import AWAIT_RETRY
from .types import AwaitReplyInput, ReplyResult


async def await_reply_impl(
    ctx: TaskContext, input: AwaitReplyInput, *, deps: SlackDeps | None = None
) -> ReplyResult:
    async with slack_dependencies(deps) as resolved:
        return await require_web(resolved).await_reply(input)


@app.task(name="slack.awaitReply", retry=AWAIT_RETRY)
async def await_reply(ctx: TaskContext, input: AwaitReplyInput) -> ReplyResult:
    return await await_reply_impl(ctx, input)
