from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import AssignConversationInput, Conversation


async def assign_conversation_impl(
    ctx: TaskContext, input: AssignConversationInput, *, deps: Deps | None = None
) -> Conversation:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.assign_conversation(input)


@app.task(name="intercom.assignConversation", retry=INTERCOM_RETRY)
async def assign_conversation(ctx: TaskContext, input: AssignConversationInput) -> Conversation:
    return await assign_conversation_impl(ctx, input)
