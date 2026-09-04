from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import IdentifyInput, IngestionResult


async def identify_impl(
    ctx: TaskContext, input: IdentifyInput, *, deps: Deps | None = None
) -> IngestionResult:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.identify(input)


@app.task(name="posthog.identify", retry=POSTHOG_NO_RETRY)
async def identify(ctx: TaskContext, input: IdentifyInput) -> IngestionResult:
    return await identify_impl(ctx, input)
