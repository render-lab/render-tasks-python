from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import UpsertDatasetRowsInput, UpsertDatasetRowsResult


async def upsert_dataset_rows_impl(
    ctx: TaskContext, input: UpsertDatasetRowsInput, *, deps: Deps | None = None
) -> UpsertDatasetRowsResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.upsert_dataset_rows(input)


@app.task(name="braintrust.upsertDatasetRows", retry=BRAINTRUST_RETRY)
async def upsert_dataset_rows(
    ctx: TaskContext, input: UpsertDatasetRowsInput
) -> UpsertDatasetRowsResult:
    return await upsert_dataset_rows_impl(ctx, input)
