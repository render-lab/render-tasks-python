from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import GroupIdentifyInput, IngestionResult


async def group_identify_impl(
    ctx: TaskContext, input: GroupIdentifyInput, *, deps: Deps | None = None
) -> IngestionResult:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.group_identify(input)


@app.task(name="posthog.groupIdentify", retry=POSTHOG_NO_RETRY)
async def group_identify(ctx: TaskContext, input: GroupIdentifyInput) -> IngestionResult:
    return await group_identify_impl(ctx, input)
