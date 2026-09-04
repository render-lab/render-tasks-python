from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import DownloadInput, DownloadResult


async def download_impl(
    ctx: TaskContext, input: DownloadInput, *, deps: Deps | None = None
) -> DownloadResult:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.download(input)


@app.task(name="gdrive.download", retry=GDRIVE_RETRY)
async def download(ctx: TaskContext, input: DownloadInput) -> DownloadResult:
    return await download_impl(ctx, input)
