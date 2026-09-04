from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_NO_RETRY
from .types import SendMessageInput, TwilioMessage


async def send_message_impl(
    ctx: TaskContext, input: SendMessageInput, *, deps: Deps | None = None
) -> TwilioMessage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.send_message(input)


@app.task(name="twilio.sendMessage", retry=TWILIO_NO_RETRY)
async def send_message(ctx: TaskContext, input: SendMessageInput) -> TwilioMessage:
    return await send_message_impl(ctx, input)
