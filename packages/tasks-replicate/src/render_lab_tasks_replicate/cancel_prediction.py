from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import CancelPredictionInput, CancelPredictionResult


async def cancel_prediction_impl(
    ctx: TaskContext, input: CancelPredictionInput, *, deps: Deps | None = None
) -> CancelPredictionResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.cancel_prediction(input)


@app.task(name="replicate.cancelPrediction", retry=REPLICATE_READ_RETRY)
async def cancel_prediction(
    ctx: TaskContext, input: CancelPredictionInput
) -> CancelPredictionResult:
    return await cancel_prediction_impl(ctx, input)
