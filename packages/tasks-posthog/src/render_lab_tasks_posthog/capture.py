from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import CaptureInput, IngestionResult


async def capture_impl(
    ctx: TaskContext, input: CaptureInput, *, deps: Deps | None = None
) -> IngestionResult:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.capture(input)


@app.task(name="posthog.capture", retry=POSTHOG_NO_RETRY)
async def capture(ctx: TaskContext, input: CaptureInput) -> IngestionResult:
    return await capture_impl(ctx, input)
