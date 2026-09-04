from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_NO_RETRY
from .types import CancelScheduledMessageInput, CancelScheduledMessageResult


async def cancel_scheduled_message_impl(
    ctx: TaskContext, input: CancelScheduledMessageInput, *, deps: Deps | None = None
) -> CancelScheduledMessageResult:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.cancel_scheduled_message(input)


@app.task(name="twilio.cancelScheduledMessage", retry=TWILIO_NO_RETRY)
async def cancel_scheduled_message(
    ctx: TaskContext, input: CancelScheduledMessageInput
) -> CancelScheduledMessageResult:
    return await cancel_scheduled_message_impl(ctx, input)
