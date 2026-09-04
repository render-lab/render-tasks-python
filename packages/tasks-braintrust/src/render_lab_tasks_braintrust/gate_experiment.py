from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_NO_RETRY
from .types import GateExperimentInput, GateExperimentResult


async def gate_experiment_impl(
    ctx: TaskContext, input: GateExperimentInput, *, deps: Deps | None = None
) -> GateExperimentResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.gate_experiment(input)


@app.task(name="braintrust.gateExperiment", retry=BRAINTRUST_NO_RETRY)
async def gate_experiment(ctx: TaskContext, input: GateExperimentInput) -> GateExperimentResult:
    return await gate_experiment_impl(ctx, input)
