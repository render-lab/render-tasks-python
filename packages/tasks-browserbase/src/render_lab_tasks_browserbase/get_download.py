from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_READ_RETRY
from .types import GetDownloadInput, GetDownloadResult


async def get_download_impl(
    ctx: TaskContext, input: GetDownloadInput, *, deps: Deps | None = None
) -> GetDownloadResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.get_download(input)


@app.task(name="browserbase.getDownload", retry=BROWSERBASE_READ_RETRY)
async def get_download(ctx: TaskContext, input: GetDownloadInput) -> GetDownloadResult:
    return await get_download_impl(ctx, input)
