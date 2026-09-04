from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import DatasetDTO, EnsureDatasetInput


async def ensure_dataset_impl(
    ctx: TaskContext, input: EnsureDatasetInput, *, deps: Deps | None = None
) -> DatasetDTO:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.ensure_dataset(input)


@app.task(name="langsmith.ensureDataset", retry=LANGSMITH_RETRY)
async def ensure_dataset(ctx: TaskContext, input: EnsureDatasetInput) -> DatasetDTO:
    return await ensure_dataset_impl(ctx, input)
