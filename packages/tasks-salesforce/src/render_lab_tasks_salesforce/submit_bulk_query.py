from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_NO_RETRY
from .types import BulkJobRef, SubmitBulkQueryInput


async def submit_bulk_query_impl(
    ctx: TaskContext, input: SubmitBulkQueryInput, *, deps: Deps | None = None
) -> BulkJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.submit_bulk_query(input)


@app.task(name="salesforce.submitBulkQuery", retry=SALESFORCE_NO_RETRY)
async def submit_bulk_query(ctx: TaskContext, input: SubmitBulkQueryInput) -> BulkJobRef:
    return await submit_bulk_query_impl(ctx, input)
