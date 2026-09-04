from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import LogExperimentRunsInput, LogExperimentRunsResult


async def log_experiment_runs_impl(
    ctx: TaskContext, input: LogExperimentRunsInput, *, deps: Deps | None = None
) -> LogExperimentRunsResult:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.log_experiment_runs(input)


@app.task(name="langsmith.logExperimentRuns", retry=LANGSMITH_RETRY)
async def log_experiment_runs(
    ctx: TaskContext, input: LogExperimentRunsInput
) -> LogExperimentRunsResult:
    return await log_experiment_runs_impl(ctx, input)
