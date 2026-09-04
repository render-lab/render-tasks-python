from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LAUNCHDARKLY_NO_RETRY
from .types import CreateFlagInput, FeatureFlagDTO


async def create_flag_impl(
    ctx: TaskContext, input: CreateFlagInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.launchdarkly.create_flag(input)


@app.task(name="launchdarkly.createFlag", retry=LAUNCHDARKLY_NO_RETRY)
async def create_flag(ctx: TaskContext, input: CreateFlagInput) -> FeatureFlagDTO:
    return await create_flag_impl(ctx, input)
