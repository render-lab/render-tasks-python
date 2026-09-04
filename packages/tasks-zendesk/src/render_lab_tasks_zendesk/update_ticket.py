from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_SAFE_WRITE_RETRY
from .types import UpdateTicketInput, UpdateTicketResult


async def update_ticket_impl(
    ctx: TaskContext, input: UpdateTicketInput, *, deps: Deps | None = None
) -> UpdateTicketResult:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.update_ticket(input)


@app.task(name="zendesk.updateTicket", retry=ZENDESK_SAFE_WRITE_RETRY)
async def update_ticket(ctx: TaskContext, input: UpdateTicketInput) -> UpdateTicketResult:
    return await update_ticket_impl(ctx, input)
