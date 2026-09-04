from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import GetTrainingInput, GetTrainingResult


async def get_training_impl(
    ctx: TaskContext, input: GetTrainingInput, *, deps: Deps | None = None
) -> GetTrainingResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.get_training(input)


@app.task(name="replicate.getTraining", retry=REPLICATE_READ_RETRY)
async def get_training(ctx: TaskContext, input: GetTrainingInput) -> GetTrainingResult:
    return await get_training_impl(ctx, input)
