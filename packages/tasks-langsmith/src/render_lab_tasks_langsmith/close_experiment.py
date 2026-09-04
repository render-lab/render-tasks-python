from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import CloseExperimentInput, CloseExperimentResult


async def close_experiment_impl(
    ctx: TaskContext, input: CloseExperimentInput, *, deps: Deps | None = None
) -> CloseExperimentResult:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.close_experiment(input)


@app.task(name="langsmith.closeExperiment", retry=LANGSMITH_RETRY)
async def close_experiment(ctx: TaskContext, input: CloseExperimentInput) -> CloseExperimentResult:
    return await close_experiment_impl(ctx, input)
