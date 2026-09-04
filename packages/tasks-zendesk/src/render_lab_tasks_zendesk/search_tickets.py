from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_READ_RETRY
from .types import SearchTicketsInput, TicketPage


async def search_tickets_impl(
    ctx: TaskContext, input: SearchTicketsInput, *, deps: Deps | None = None
) -> TicketPage:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.search_tickets(input)


@app.task(name="zendesk.searchTickets", retry=ZENDESK_READ_RETRY)
async def search_tickets(ctx: TaskContext, input: SearchTicketsInput) -> TicketPage:
    return await search_tickets_impl(ctx, input)
