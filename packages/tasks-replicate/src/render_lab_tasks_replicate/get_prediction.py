from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_READ_RETRY
from .types import GetPredictionInput, GetPredictionResult


async def get_prediction_impl(
    ctx: TaskContext, input: GetPredictionInput, *, deps: Deps | None = None
) -> GetPredictionResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.get_prediction(input)


@app.task(name="replicate.getPrediction", retry=REPLICATE_READ_RETRY)
async def get_prediction(ctx: TaskContext, input: GetPredictionInput) -> GetPredictionResult:
    return await get_prediction_impl(ctx, input)
