from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import E2B_RETRY
from .types import ListFilesInput, ListFilesResult


async def list_files_impl(
    ctx: TaskContext, input: ListFilesInput, *, deps: Deps | None = None
) -> ListFilesResult:
    async with dependencies(deps) as resolved:
        return await resolved.e2b.list_files(input)


@app.task(name="e2b.listFiles", retry=E2B_RETRY)
async def list_files(ctx: TaskContext, input: ListFilesInput) -> ListFilesResult:
    return await list_files_impl(ctx, input)
