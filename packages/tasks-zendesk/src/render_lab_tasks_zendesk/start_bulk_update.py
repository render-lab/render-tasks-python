from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ZENDESK_SAFE_WRITE_RETRY
from .types import StartBulkUpdateInput, ZendeskJobRef


async def start_bulk_update_impl(
    ctx: TaskContext, input: StartBulkUpdateInput, *, deps: Deps | None = None
) -> ZendeskJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.zendesk.start_bulk_update(input)


@app.task(name="zendesk.startBulkUpdate", retry=ZENDESK_SAFE_WRITE_RETRY)
async def start_bulk_update(ctx: TaskContext, input: StartBulkUpdateInput) -> ZendeskJobRef:
    return await start_bulk_update_impl(ctx, input)
