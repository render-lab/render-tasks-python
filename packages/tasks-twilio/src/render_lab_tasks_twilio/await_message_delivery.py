from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_AWAIT_RETRY
from .types import AwaitMessageDeliveryInput, TwilioMessage


async def await_message_delivery_impl(
    ctx: TaskContext, input: AwaitMessageDeliveryInput, *, deps: Deps | None = None
) -> TwilioMessage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.await_message_delivery(input)


@app.task(name="twilio.awaitMessageDelivery", retry=TWILIO_AWAIT_RETRY)
async def await_message_delivery(
    ctx: TaskContext, input: AwaitMessageDeliveryInput
) -> TwilioMessage:
    return await await_message_delivery_impl(ctx, input)
