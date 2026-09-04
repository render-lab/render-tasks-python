from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SALESFORCE_SAFE_WRITE_RETRY
from .types import RecordMutationResult, UpsertRecordInput


async def upsert_record_impl(
    ctx: TaskContext, input: UpsertRecordInput, *, deps: Deps | None = None
) -> RecordMutationResult:
    async with dependencies(deps) as resolved:
        return await resolved.salesforce.upsert_record(input)


@app.task(name="salesforce.upsertRecord", retry=SALESFORCE_SAFE_WRITE_RETRY)
async def upsert_record(ctx: TaskContext, input: UpsertRecordInput) -> RecordMutationResult:
    return await upsert_record_impl(ctx, input)
