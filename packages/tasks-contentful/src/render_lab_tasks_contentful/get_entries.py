from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_RETRY
from .types import EntryCollection, GetEntriesInput


async def get_entries_impl(
    ctx: TaskContext, input: GetEntriesInput, *, deps: Deps | None = None
) -> EntryCollection:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.get_entries(input)


@app.task(name="contentful.getEntries", retry=CONTENTFUL_RETRY)
async def get_entries(ctx: TaskContext, input: GetEntriesInput) -> EntryCollection:
    return await get_entries_impl(ctx, input)
