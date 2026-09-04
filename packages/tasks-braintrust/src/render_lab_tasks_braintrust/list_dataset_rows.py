from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import ListDatasetRowsInput, ListDatasetRowsResult


async def list_dataset_rows_impl(
    ctx: TaskContext, input: ListDatasetRowsInput, *, deps: Deps | None = None
) -> ListDatasetRowsResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.list_dataset_rows(input)


@app.task(name="braintrust.listDatasetRows", retry=BRAINTRUST_RETRY)
async def list_dataset_rows(ctx: TaskContext, input: ListDatasetRowsInput) -> ListDatasetRowsResult:
    return await list_dataset_rows_impl(ctx, input)
