from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_READ_RETRY
from .types import ListMessagesInput, MessagePage


async def list_messages_impl(
    ctx: TaskContext, input: ListMessagesInput, *, deps: Deps | None = None
) -> MessagePage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.list_messages(input)


@app.task(name="twilio.listMessages", retry=TWILIO_READ_RETRY)
async def list_messages(ctx: TaskContext, input: ListMessagesInput) -> MessagePage:
    return await list_messages_impl(ctx, input)
