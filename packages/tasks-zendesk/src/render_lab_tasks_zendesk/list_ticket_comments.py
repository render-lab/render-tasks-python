from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_READ_RETRY
from .types import CommentPage, ListTicketCommentsInput


async def list_ticket_comments_impl(
    ctx: TaskContext, input: ListTicketCommentsInput, *, deps: Deps | None = None
) -> CommentPage:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.list_ticket_comments(input)


@app.task(name="zendesk.listTicketComments", retry=ZENDESK_READ_RETRY)
async def list_ticket_comments(ctx: TaskContext, input: ListTicketCommentsInput) -> CommentPage:
    return await list_ticket_comments_impl(ctx, input)
