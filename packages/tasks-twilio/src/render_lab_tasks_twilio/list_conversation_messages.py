from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_READ_RETRY
from .types import ConversationMessagePage, ListConversationMessagesInput


async def list_conversation_messages_impl(
    ctx: TaskContext, input: ListConversationMessagesInput, *, deps: Deps | None = None
) -> ConversationMessagePage:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.list_conversation_messages(input)


@app.task(name="twilio.listConversationMessages", retry=TWILIO_READ_RETRY)
async def list_conversation_messages(
    ctx: TaskContext, input: ListConversationMessagesInput
) -> ConversationMessagePage:
    return await list_conversation_messages_impl(ctx, input)
