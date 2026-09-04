from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_READ_RETRY
from .types import IncrementalExportTicketsInput, IncrementalTicketPage


async def incremental_export_tickets_impl(
    ctx: TaskContext, input: IncrementalExportTicketsInput, *, deps: Deps | None = None
) -> IncrementalTicketPage:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.incremental_export_tickets(input)


@app.task(name="zendesk.incrementalExportTickets", retry=ZENDESK_READ_RETRY)
async def incremental_export_tickets(
    ctx: TaskContext, input: IncrementalExportTicketsInput
) -> IncrementalTicketPage:
    return await incremental_export_tickets_impl(ctx, input)
