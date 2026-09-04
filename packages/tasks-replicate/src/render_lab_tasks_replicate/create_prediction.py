from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_NO_RETRY
from .types import CreatePredictionInput, CreatePredictionResult


async def create_prediction_impl(
    ctx: TaskContext, input: CreatePredictionInput, *, deps: Deps | None = None
) -> CreatePredictionResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.create_prediction(input)


@app.task(name="replicate.createPrediction", retry=REPLICATE_NO_RETRY)
async def create_prediction(
    ctx: TaskContext, input: CreatePredictionInput
) -> CreatePredictionResult:
    return await create_prediction_impl(ctx, input)
