from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import FeatureFlagDTO, SetFlagRolloutInput


async def set_flag_rollout_impl(
    ctx: TaskContext, input: SetFlagRolloutInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.set_flag_rollout(input)


@app.task(name="launchdarkly.setFlagRollout", retry=LAUNCHDARKLY_RETRY)
async def set_flag_rollout(ctx: TaskContext, input: SetFlagRolloutInput) -> FeatureFlagDTO:
    return await set_flag_rollout_impl(ctx, input)
