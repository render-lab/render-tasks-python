from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import ExperimentStatsDTO, GetExperimentStatsInput


async def get_experiment_stats_impl(
    ctx: TaskContext, input: GetExperimentStatsInput, *, deps: Deps | None = None
) -> ExperimentStatsDTO:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.get_experiment_stats(input)


@app.task(name="langsmith.getExperimentStats", retry=LANGSMITH_RETRY)
async def get_experiment_stats(
    ctx: TaskContext, input: GetExperimentStatsInput
) -> ExperimentStatsDTO:
    return await get_experiment_stats_impl(ctx, input)
