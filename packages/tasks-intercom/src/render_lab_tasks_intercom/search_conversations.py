from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import Conversation, SearchConversationsInput


async def search_conversations_impl(
    ctx: TaskContext, input: SearchConversationsInput, *, deps: Deps | None = None
) -> list[Conversation]:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.search_conversations(input)


@app.task(name="intercom.searchConversations", retry=INTERCOM_RETRY)
async def search_conversations(
    ctx: TaskContext, input: SearchConversationsInput
) -> list[Conversation]:
    return await search_conversations_impl(ctx, input)
