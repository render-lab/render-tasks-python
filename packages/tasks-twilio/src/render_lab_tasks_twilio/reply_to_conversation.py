from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_NO_RETRY
from .types import ConversationMessage, ReplyToConversationInput


async def reply_to_conversation_impl(
    ctx: TaskContext, input: ReplyToConversationInput, *, deps: Deps | None = None
) -> ConversationMessage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.reply_to_conversation(input)


@app.task(name="twilio.replyToConversation", retry=TWILIO_NO_RETRY)
async def reply_to_conversation(
    ctx: TaskContext, input: ReplyToConversationInput
) -> ConversationMessage:
    return await reply_to_conversation_impl(ctx, input)
