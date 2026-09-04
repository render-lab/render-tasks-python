from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_READ_RETRY
from .types import GetRecordInput, SalesforceRecord


async def get_record_impl(
    ctx: TaskContext, input: GetRecordInput, *, deps: Deps | None = None
) -> SalesforceRecord:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.get_record(input)


@app.task(name="salesforce.getRecord", retry=SALESFORCE_READ_RETRY)
async def get_record(ctx: TaskContext, input: GetRecordInput) -> SalesforceRecord:
    return await get_record_impl(ctx, input)
