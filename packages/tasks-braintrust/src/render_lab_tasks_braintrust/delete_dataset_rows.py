from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import DeleteDatasetRowsInput, DeleteDatasetRowsResult


async def delete_dataset_rows_impl(
    ctx: TaskContext, input: DeleteDatasetRowsInput, *, deps: Deps | None = None
) -> DeleteDatasetRowsResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.delete_dataset_rows(input)


@app.task(name="braintrust.deleteDatasetRows", retry=BRAINTRUST_RETRY)
async def delete_dataset_rows(
    ctx: TaskContext, input: DeleteDatasetRowsInput
) -> DeleteDatasetRowsResult:
    return await delete_dataset_rows_impl(ctx, input)
