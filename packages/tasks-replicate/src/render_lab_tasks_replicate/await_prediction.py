from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_AWAIT_PREDICTION_RETRY
from .types import AwaitPredictionInput, AwaitPredictionResult


async def await_prediction_impl(
    ctx: TaskContext, input: AwaitPredictionInput, *, deps: Deps | None = None
) -> AwaitPredictionResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.await_prediction(input)


@app.task(name="replicate.awaitPrediction", retry=REPLICATE_AWAIT_PREDICTION_RETRY)
async def await_prediction(ctx: TaskContext, input: AwaitPredictionInput) -> AwaitPredictionResult:
    return await await_prediction_impl(ctx, input)
