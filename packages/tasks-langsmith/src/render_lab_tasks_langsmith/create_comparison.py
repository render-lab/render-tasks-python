from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import ComparisonDTO, CreateComparisonInput


async def create_comparison_impl(
    ctx: TaskContext, input: CreateComparisonInput, *, deps: Deps | None = None
) -> ComparisonDTO:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.create_comparison(input)


@app.task(name="langsmith.createComparison", retry=LANGSMITH_RETRY)
async def create_comparison(ctx: TaskContext, input: CreateComparisonInput) -> ComparisonDTO:
    return await create_comparison_impl(ctx, input)
