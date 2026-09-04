from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import FeatureFlagDTO, RemoveFlagTargetInput


async def remove_flag_target_impl(
    ctx: TaskContext, input: RemoveFlagTargetInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.remove_flag_target(input)


@app.task(name="launchdarkly.removeFlagTarget", retry=LAUNCHDARKLY_RETRY)
async def remove_flag_target(ctx: TaskContext, input: RemoveFlagTargetInput) -> FeatureFlagDTO:
    return await remove_flag_target_impl(ctx, input)
