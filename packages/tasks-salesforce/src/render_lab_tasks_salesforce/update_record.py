from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_SAFE_WRITE_RETRY
from .types import UpdateRecordInput, UpdateRecordResult


async def update_record_impl(
    ctx: TaskContext, input: UpdateRecordInput, *, deps: Deps | None = None
) -> UpdateRecordResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.update_record(input)


@app.task(name="salesforce.updateRecord", retry=SALESFORCE_SAFE_WRITE_RETRY)
async def update_record(ctx: TaskContext, input: UpdateRecordInput) -> UpdateRecordResult:
    return await update_record_impl(ctx, input)
