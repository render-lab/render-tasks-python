from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import Conversation, GetConversationInput


async def get_conversation_impl(
    ctx: TaskContext, input: GetConversationInput, *, deps: Deps | None = None
) -> Conversation:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.get_conversation(input)


@app.task(name="intercom.getConversation", retry=INTERCOM_RETRY)
async def get_conversation(ctx: TaskContext, input: GetConversationInput) -> Conversation:
    return await get_conversation_impl(ctx, input)
