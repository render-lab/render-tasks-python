from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_READ_RETRY
from .types import BulkResults, GetBulkResultsInput


async def get_bulk_results_impl(
    ctx: TaskContext, input: GetBulkResultsInput, *, deps: Deps | None = None
) -> BulkResults:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.get_bulk_results(input)


@app.task(name="salesforce.getBulkResults", retry=SALESFORCE_READ_RETRY)
async def get_bulk_results(ctx: TaskContext, input: GetBulkResultsInput) -> BulkResults:
    return await get_bulk_results_impl(ctx, input)
