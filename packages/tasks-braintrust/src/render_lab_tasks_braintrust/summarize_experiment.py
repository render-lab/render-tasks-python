from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import ExperimentSummaryDTO, SummarizeExperimentInput


async def summarize_experiment_impl(
    ctx: TaskContext, input: SummarizeExperimentInput, *, deps: Deps | None = None
) -> ExperimentSummaryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.summarize_experiment(input)


@app.task(name="braintrust.summarizeExperiment", retry=BRAINTRUST_RETRY)
async def summarize_experiment(
    ctx: TaskContext, input: SummarizeExperimentInput
) -> ExperimentSummaryDTO:
    return await summarize_experiment_impl(ctx, input)
