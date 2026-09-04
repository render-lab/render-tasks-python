from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import AWAIT_REPLY_RETRY
from .types import AwaitReplyInput, AwaitReplyResult


async def await_reply_impl(
    ctx: TaskContext, input: AwaitReplyInput, *, deps: Deps | None = None
) -> AwaitReplyResult:
    async with dependencies(deps) as resolved:
        if resolved.inbox is None:
            return await resolved.resend.await_reply(input)
        reply = await resolved.inbox.find_reply(input)
        if reply is None:
            raise RuntimeError(
                f"awaitReply: no reply yet for {input['correlationId']} to {input['toAddress']}"
            )
        return {
            "replied": True,
            "from": reply["from"],
            "text": reply["text"],
            "receivedAt": reply["receivedAt"],
        }


@app.task(name="resend.awaitReply", retry=AWAIT_REPLY_RETRY)
async def await_reply(ctx: TaskContext, input: AwaitReplyInput) -> AwaitReplyResult:
    return await await_reply_impl(ctx, input)
