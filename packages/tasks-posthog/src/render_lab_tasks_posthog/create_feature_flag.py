from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import CreateFeatureFlagInput, FeatureFlagDTO


async def create_feature_flag_impl(
    ctx: TaskContext, input: CreateFeatureFlagInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.create_feature_flag(input)


@app.task(name="posthog.createFeatureFlag", retry=POSTHOG_NO_RETRY)
async def create_feature_flag(ctx: TaskContext, input: CreateFeatureFlagInput) -> FeatureFlagDTO:
    return await create_feature_flag_impl(ctx, input)
