from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_RETRY
from .types import EvaluateFlagsInput, EvaluateFlagsResult


async def evaluate_flags_impl(
    ctx: TaskContext, input: EvaluateFlagsInput, *, deps: Deps | None = None
) -> EvaluateFlagsResult:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.evaluate_flags(input)


@app.task(name="posthog.evaluateFlags", retry=POSTHOG_RETRY)
async def evaluate_flags(ctx: TaskContext, input: EvaluateFlagsInput) -> EvaluateFlagsResult:
    return await evaluate_flags_impl(ctx, input)
