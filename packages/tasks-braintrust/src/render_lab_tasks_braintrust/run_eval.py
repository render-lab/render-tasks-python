from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_NO_RETRY
from .types import ExperimentSummaryDTO, RunEvalInput


async def run_eval_impl(
    ctx: TaskContext, input: RunEvalInput, *, deps: Deps | None = None
) -> ExperimentSummaryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.run_eval(input)


@app.task(name="braintrust.runEval", retry=BRAINTRUST_NO_RETRY)
async def run_eval(ctx: TaskContext, input: RunEvalInput) -> ExperimentSummaryDTO:
    return await run_eval_impl(ctx, input)
