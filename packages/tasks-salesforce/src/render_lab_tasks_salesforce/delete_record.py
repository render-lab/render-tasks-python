from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_SAFE_WRITE_RETRY
from .types import DeleteRecordInput, DeleteRecordResult


async def delete_record_impl(
    ctx: TaskContext, input: DeleteRecordInput, *, deps: Deps | None = None
) -> DeleteRecordResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.delete_record(input)


@app.task(name="salesforce.deleteRecord", retry=SALESFORCE_SAFE_WRITE_RETRY)
async def delete_record(ctx: TaskContext, input: DeleteRecordInput) -> DeleteRecordResult:
    return await delete_record_impl(ctx, input)
