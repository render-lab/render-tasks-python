from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_RETRY
from .types import FeatureFlagDTO, UpdateFeatureFlagInput


async def update_feature_flag_impl(
    ctx: TaskContext, input: UpdateFeatureFlagInput, *, deps: Deps | None = None
) -> FeatureFlagDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.update_feature_flag(input)


@app.task(name="posthog.updateFeatureFlag", retry=POSTHOG_RETRY)
async def update_feature_flag(ctx: TaskContext, input: UpdateFeatureFlagInput) -> FeatureFlagDTO:
    return await update_feature_flag_impl(ctx, input)
