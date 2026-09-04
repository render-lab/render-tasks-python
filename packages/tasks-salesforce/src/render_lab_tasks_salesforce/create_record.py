from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_NO_RETRY
from .types import CreateRecordInput, RecordMutationResult


async def create_record_impl(
    ctx: TaskContext, input: CreateRecordInput, *, deps: Deps | None = None
) -> RecordMutationResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.create_record(input)


@app.task(name="salesforce.createRecord", retry=SALESFORCE_NO_RETRY)
async def create_record(ctx: TaskContext, input: CreateRecordInput) -> RecordMutationResult:
    return await create_record_impl(ctx, input)
