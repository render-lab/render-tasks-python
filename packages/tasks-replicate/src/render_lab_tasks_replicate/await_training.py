from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_AWAIT_TRAINING_RETRY
from .types import AwaitTrainingInput, AwaitTrainingResult


async def await_training_impl(
    ctx: TaskContext, input: AwaitTrainingInput, *, deps: Deps | None = None
) -> AwaitTrainingResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.await_training(input)


@app.task(name="replicate.awaitTraining", retry=REPLICATE_AWAIT_TRAINING_RETRY)
async def await_training(ctx: TaskContext, input: AwaitTrainingInput) -> AwaitTrainingResult:
    return await await_training_impl(ctx, input)
