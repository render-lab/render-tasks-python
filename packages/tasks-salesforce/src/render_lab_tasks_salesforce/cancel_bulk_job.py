from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_SAFE_WRITE_RETRY
from .types import CancelBulkJobInput, CancelBulkJobResult


async def cancel_bulk_job_impl(
    ctx: TaskContext, input: CancelBulkJobInput, *, deps: Deps | None = None
) -> CancelBulkJobResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.cancel_bulk_job(input)


@app.task(name="salesforce.cancelBulkJob", retry=SALESFORCE_SAFE_WRITE_RETRY)
async def cancel_bulk_job(ctx: TaskContext, input: CancelBulkJobInput) -> CancelBulkJobResult:
    return await cancel_bulk_job_impl(ctx, input)
