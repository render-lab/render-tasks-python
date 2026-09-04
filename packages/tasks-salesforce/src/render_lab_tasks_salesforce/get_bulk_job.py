from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_READ_RETRY
from .types import BulkJob, GetBulkJobInput


async def get_bulk_job_impl(
    ctx: TaskContext, input: GetBulkJobInput, *, deps: Deps | None = None
) -> BulkJob:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.get_bulk_job(input)


@app.task(name="salesforce.getBulkJob", retry=SALESFORCE_READ_RETRY)
async def get_bulk_job(ctx: TaskContext, input: GetBulkJobInput) -> BulkJob:
    return await get_bulk_job_impl(ctx, input)
