from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import ArchiveInput, ArchiveResult


async def archive_impl(
    ctx: TaskContext, input: ArchiveInput, *, deps: Deps | None = None
) -> ArchiveResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.archive(input)


@app.task(name="gmail.archive", retry=GMAIL_RETRY)
async def archive(ctx: TaskContext, input: ArchiveInput) -> ArchiveResult:
    return await archive_impl(ctx, input)
