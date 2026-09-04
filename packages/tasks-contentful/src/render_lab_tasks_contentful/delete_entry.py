from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_RETRY
from .types import DeleteEntryInput, DeleteEntryResult


async def delete_entry_impl(
    ctx: TaskContext, input: DeleteEntryInput, *, deps: Deps | None = None
) -> DeleteEntryResult:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.delete_entry(input)


@app.task(name="contentful.deleteEntry", retry=CONTENTFUL_RETRY)
async def delete_entry(ctx: TaskContext, input: DeleteEntryInput) -> DeleteEntryResult:
    return await delete_entry_impl(ctx, input)
