from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_READ_RETRY
from .types import GetTicketInput, ZendeskTicket


async def get_ticket_impl(
    ctx: TaskContext, input: GetTicketInput, *, deps: Deps | None = None
) -> ZendeskTicket:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.get_ticket(input)


@app.task(name="zendesk.getTicket", retry=ZENDESK_READ_RETRY)
async def get_ticket(ctx: TaskContext, input: GetTicketInput) -> ZendeskTicket:
    return await get_ticket_impl(ctx, input)
