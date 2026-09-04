from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_NO_RETRY
from .types import BulkJobRef, SubmitBulkIngestInput


async def submit_bulk_ingest_impl(
    ctx: TaskContext, input: SubmitBulkIngestInput, *, deps: Deps | None = None
) -> BulkJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.submit_bulk_ingest(input)


@app.task(name="salesforce.submitBulkIngest", retry=SALESFORCE_NO_RETRY)
async def submit_bulk_ingest(ctx: TaskContext, input: SubmitBulkIngestInput) -> BulkJobRef:
    return await submit_bulk_ingest_impl(ctx, input)
