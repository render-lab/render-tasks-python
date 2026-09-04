from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import GetModelInput, GetModelResult


async def get_model_impl(
    ctx: TaskContext, input: GetModelInput, *, deps: Deps | None = None
) -> GetModelResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.get_model(input)


@app.task(name="replicate.getModel", retry=REPLICATE_READ_RETRY)
async def get_model(ctx: TaskContext, input: GetModelInput) -> GetModelResult:
    return await get_model_impl(ctx, input)
