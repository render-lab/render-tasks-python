from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_NO_RETRY
from .types import ReplyInput, ThreadReplyResult


async def reply_impl(
    ctx: TaskContext, input: ReplyInput, *, deps: Deps | None = None
) -> ThreadReplyResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.reply(input)


@app.task(name="gmail.reply", retry=GMAIL_NO_RETRY)
async def reply(ctx: TaskContext, input: ReplyInput) -> ThreadReplyResult:
    return await reply_impl(ctx, input)
