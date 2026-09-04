from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import CancelTrainingInput, CancelTrainingResult


async def cancel_training_impl(
    ctx: TaskContext, input: CancelTrainingInput, *, deps: Deps | None = None
) -> CancelTrainingResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.cancel_training(input)


@app.task(name="replicate.cancelTraining", retry=REPLICATE_READ_RETRY)
async def cancel_training(ctx: TaskContext, input: CancelTrainingInput) -> CancelTrainingResult:
    return await cancel_training_impl(ctx, input)
