from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import CloseConversationInput, Conversation


async def close_conversation_impl(
    ctx: TaskContext, input: CloseConversationInput, *, deps: Deps | None = None
) -> Conversation:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.close_conversation(input)


@app.task(name="intercom.closeConversation", retry=INTERCOM_RETRY)
async def close_conversation(ctx: TaskContext, input: CloseConversationInput) -> Conversation:
    return await close_conversation_impl(ctx, input)
