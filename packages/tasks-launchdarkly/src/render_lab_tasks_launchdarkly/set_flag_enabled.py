from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import FeatureFlagDTO, SetFlagEnabledInput


async def set_flag_enabled_impl(
    ctx: TaskContext, input: SetFlagEnabledInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.set_flag_enabled(input)


@app.task(name="launchdarkly.setFlagEnabled", retry=LAUNCHDARKLY_RETRY)
async def set_flag_enabled(ctx: TaskContext, input: SetFlagEnabledInput) -> FeatureFlagDTO:
    return await set_flag_enabled_impl(ctx, input)
