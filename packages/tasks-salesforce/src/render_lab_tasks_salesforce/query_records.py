from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_READ_RETRY
from .types import QueryRecordsInput, QueryRecordsResult


async def query_records_impl(
    ctx: TaskContext, input: QueryRecordsInput, *, deps: Deps | None = None
) -> QueryRecordsResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.query_records(input)


@app.task(name="salesforce.queryRecords", retry=SALESFORCE_READ_RETRY)
async def query_records(ctx: TaskContext, input: QueryRecordsInput) -> QueryRecordsResult:
    return await query_records_impl(ctx, input)
