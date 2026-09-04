from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import ReplyInput, ReplyResult


async def reply_impl(
    ctx: TaskContext, input: ReplyInput, *, deps: Deps | None = None
) -> ReplyResult:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.reply(input)


@app.task(name="intercom.reply", retry=INTERCOM_RETRY)
async def reply(ctx: TaskContext, input: ReplyInput) -> ReplyResult:
    return await reply_impl(ctx, input)
