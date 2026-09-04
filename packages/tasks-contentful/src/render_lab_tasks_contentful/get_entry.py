from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_RETRY
from .types import EntryDTO, GetEntryInput


async def get_entry_impl(
    ctx: TaskContext, input: GetEntryInput, *, deps: Deps | None = None
) -> EntryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.get_entry(input)


@app.task(name="contentful.getEntry", retry=CONTENTFUL_RETRY)
async def get_entry(ctx: TaskContext, input: GetEntryInput) -> EntryDTO:
    return await get_entry_impl(ctx, input)
