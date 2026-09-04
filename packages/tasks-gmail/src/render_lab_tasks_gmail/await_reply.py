from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import AWAIT_REPLY_RETRY
from .types import AwaitReplyInput, GmailMessage


async def await_reply_impl(
    ctx: TaskContext, input: AwaitReplyInput, *, deps: Deps | None = None
) -> GmailMessage:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.await_reply(input)


@app.task(name="gmail.awaitReply", retry=AWAIT_REPLY_RETRY)
async def await_reply(ctx: TaskContext, input: AwaitReplyInput) -> GmailMessage:
    return await await_reply_impl(ctx, input)
