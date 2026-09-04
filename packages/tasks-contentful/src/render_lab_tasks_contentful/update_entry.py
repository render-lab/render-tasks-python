from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import EntryDTO, UpdateEntryInput


async def update_entry_impl(
    ctx: TaskContext, input: UpdateEntryInput, *, deps: Deps | None = None
) -> EntryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.update_entry(input)


@app.task(name="contentful.updateEntry", retry=CONTENTFUL_NO_RETRY)
async def update_entry(ctx: TaskContext, input: UpdateEntryInput) -> EntryDTO:
    return await update_entry_impl(ctx, input)
