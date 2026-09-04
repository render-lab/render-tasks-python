from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_RETRY
from .types import FeatureFlagDTO, GetFlagInput


async def get_flag_impl(
    ctx: TaskContext, input: GetFlagInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.get_flag(input)


@app.task(name="launchdarkly.getFlag", retry=LAUNCHDARKLY_RETRY)
async def get_flag(ctx: TaskContext, input: GetFlagInput) -> FeatureFlagDTO:
    return await get_flag_impl(ctx, input)
