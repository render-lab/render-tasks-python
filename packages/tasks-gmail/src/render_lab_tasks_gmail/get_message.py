from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import GetMessageInput, GmailFullMessage


async def get_message_impl(
    ctx: TaskContext, input: GetMessageInput, *, deps: Deps | None = None
) -> GmailFullMessage:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.get_message(input)


@app.task(name="gmail.getMessage", retry=GMAIL_RETRY)
async def get_message(ctx: TaskContext, input: GetMessageInput) -> GmailFullMessage:
    return await get_message_impl(ctx, input)
