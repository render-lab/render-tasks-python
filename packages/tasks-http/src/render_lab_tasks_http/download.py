from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HTTP_RETRY
from .types import DownloadInput, DownloadResult


async def download_impl(
    ctx: TaskContext, input: DownloadInput, *, deps: Deps | None = None
) -> DownloadResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.download(input)


@app.task(name="http.download", retry=HTTP_RETRY)
async def download(ctx: TaskContext, input: DownloadInput) -> DownloadResult:
    return await download_impl(ctx, input)
