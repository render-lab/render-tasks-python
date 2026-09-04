from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import STRIPE_RETRY
from .types import DunningStepInput, DunningStepResult


async def dunning_step_impl(
    ctx: TaskContext, input: DunningStepInput, *, deps: Deps | None = None
) -> DunningStepResult:
    async with dependencies(deps) as resolved:
        return await resolved.stripe.dunning_step(input)


@app.task(name="stripe.dunningStep", retry=STRIPE_RETRY)
async def dunning_step(ctx: TaskContext, input: DunningStepInput) -> DunningStepResult:
    return await dunning_step_impl(ctx, input)
