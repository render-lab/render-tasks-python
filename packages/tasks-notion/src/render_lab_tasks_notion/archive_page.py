from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import ArchivePageInput, ArchivePageResult


async def archive_page_impl(
    ctx: TaskContext, input: ArchivePageInput, *, deps: Deps | None = None
) -> ArchivePageResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.archive_page(input)


@app.task(name="notion.archivePage", retry=NOTION_RETRY)
async def archive_page(ctx: TaskContext, input: ArchivePageInput) -> ArchivePageResult:
    return await archive_page_impl(ctx, input)
