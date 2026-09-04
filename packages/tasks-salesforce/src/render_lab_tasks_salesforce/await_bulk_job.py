from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_AWAIT_RETRY
from .types import AwaitBulkJobInput, BulkJob


async def await_bulk_job_impl(
    ctx: TaskContext, input: AwaitBulkJobInput, *, deps: Deps | None = None
) -> BulkJob:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.await_bulk_job(input)


@app.task(name="salesforce.awaitBulkJob", retry=SALESFORCE_AWAIT_RETRY)
async def await_bulk_job(ctx: TaskContext, input: AwaitBulkJobInput) -> BulkJob:
    return await await_bulk_job_impl(ctx, input)
