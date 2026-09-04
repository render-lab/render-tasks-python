from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import CaptureBatchInput, IngestionResult


async def capture_batch_impl(
    ctx: TaskContext, input: CaptureBatchInput, *, deps: Deps | None = None
) -> IngestionResult:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.capture_batch(input)


@app.task(name="posthog.captureBatch", retry=POSTHOG_NO_RETRY)
async def capture_batch(ctx: TaskContext, input: CaptureBatchInput) -> IngestionResult:
    return await capture_batch_impl(ctx, input)
