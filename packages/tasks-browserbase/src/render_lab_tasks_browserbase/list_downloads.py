from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_READ_RETRY
from .types import ListDownloadsInput, ListDownloadsResult


async def list_downloads_impl(
    ctx: TaskContext, input: ListDownloadsInput, *, deps: Deps | None = None
) -> ListDownloadsResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.list_downloads(input)


@app.task(name="browserbase.listDownloads", retry=BROWSERBASE_READ_RETRY)
async def list_downloads(ctx: TaskContext, input: ListDownloadsInput) -> ListDownloadsResult:
    return await list_downloads_impl(ctx, input)
