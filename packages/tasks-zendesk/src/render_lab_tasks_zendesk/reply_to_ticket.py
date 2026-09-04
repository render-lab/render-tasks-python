from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_NO_RETRY
from .types import ReplyToTicketInput, ReplyToTicketResult


async def reply_to_ticket_impl(
    ctx: TaskContext, input: ReplyToTicketInput, *, deps: Deps | None = None
) -> ReplyToTicketResult:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.reply_to_ticket(input)


@app.task(name="zendesk.replyToTicket", retry=ZENDESK_NO_RETRY)
async def reply_to_ticket(ctx: TaskContext, input: ReplyToTicketInput) -> ReplyToTicketResult:
    return await reply_to_ticket_impl(ctx, input)
