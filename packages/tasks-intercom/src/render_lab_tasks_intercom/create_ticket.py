from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import INTERCOM_RETRY
from .types import CreateTicketInput, CreateTicketResult


async def create_ticket_impl(
    ctx: TaskContext, input: CreateTicketInput, *, deps: Deps | None = None
) -> CreateTicketResult:
    async with dependencies(deps) as resolved:
        return await resolved.intercom.create_ticket(input)


@app.task(name="intercom.createTicket", retry=INTERCOM_RETRY)
async def create_ticket(ctx: TaskContext, input: CreateTicketInput) -> CreateTicketResult:
    return await create_ticket_impl(ctx, input)
