from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import ShareInput, ShareResult


async def share_impl(
    ctx: TaskContext, input: ShareInput, *, deps: Deps | None = None
) -> ShareResult:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.share(input)


@app.task(name="gdrive.share", retry=GDRIVE_RETRY)
async def share(ctx: TaskContext, input: ShareInput) -> ShareResult:
    return await share_impl(ctx, input)
