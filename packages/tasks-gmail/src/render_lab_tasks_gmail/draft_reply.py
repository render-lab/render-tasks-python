from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import DraftReplyInput, DraftReplyResult


async def draft_reply_impl(
    ctx: TaskContext, input: DraftReplyInput, *, deps: Deps | None = None
) -> DraftReplyResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.draft_reply(input)


@app.task(name="gmail.draftReply", retry=GMAIL_RETRY)
async def draft_reply(ctx: TaskContext, input: DraftReplyInput) -> DraftReplyResult:
    return await draft_reply_impl(ctx, input)
