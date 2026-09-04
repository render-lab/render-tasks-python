from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_NO_RETRY
from .types import CreateTrainingInput, CreateTrainingResult


async def create_training_impl(
    ctx: TaskContext, input: CreateTrainingInput, *, deps: Deps | None = None
) -> CreateTrainingResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.create_training(input)


@app.task(name="replicate.createTraining", retry=REPLICATE_NO_RETRY)
async def create_training(ctx: TaskContext, input: CreateTrainingInput) -> CreateTrainingResult:
    return await create_training_impl(ctx, input)
