from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import EnsureExperimentInput, ExperimentDTO


async def ensure_experiment_impl(
    ctx: TaskContext, input: EnsureExperimentInput, *, deps: Deps | None = None
) -> ExperimentDTO:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.ensure_experiment(input)


@app.task(name="braintrust.ensureExperiment", retry=BRAINTRUST_RETRY)
async def ensure_experiment(ctx: TaskContext, input: EnsureExperimentInput) -> ExperimentDTO:
    return await ensure_experiment_impl(ctx, input)
