from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_READ_RETRY
from .types import GetMessageInput, TwilioMessage


async def get_message_impl(
    ctx: TaskContext, input: GetMessageInput, *, deps: Deps | None = None
) -> TwilioMessage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.get_message(input)


@app.task(name="twilio.getMessage", retry=TWILIO_READ_RETRY)
async def get_message(ctx: TaskContext, input: GetMessageInput) -> TwilioMessage:
    return await get_message_impl(ctx, input)
