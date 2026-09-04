from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import LogExperimentResultsInput, LogExperimentResultsResult


async def log_experiment_results_impl(
    ctx: TaskContext, input: LogExperimentResultsInput, *, deps: Deps | None = None
) -> LogExperimentResultsResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.log_experiment_results(input)


@app.task(name="braintrust.logExperimentResults", retry=BRAINTRUST_RETRY)
async def log_experiment_results(
    ctx: TaskContext, input: LogExperimentResultsInput
) -> LogExperimentResultsResult:
    return await log_experiment_results_impl(ctx, input)
