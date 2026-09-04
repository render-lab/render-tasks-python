from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import AddFlagTargetInput, FeatureFlagDTO


async def add_flag_target_impl(
    ctx: TaskContext, input: AddFlagTargetInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.add_flag_target(input)


@app.task(name="launchdarkly.addFlagTarget", retry=LAUNCHDARKLY_RETRY)
async def add_flag_target(ctx: TaskContext, input: AddFlagTargetInput) -> FeatureFlagDTO:
    return await add_flag_target_impl(ctx, input)
