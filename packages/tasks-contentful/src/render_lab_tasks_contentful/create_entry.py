from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import CreateEntryInput, EntryDTO


async def create_entry_impl(
    ctx: TaskContext, input: CreateEntryInput, *, deps: Deps | None = None
) -> EntryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.create_entry(input)


@app.task(name="contentful.createEntry", retry=CONTENTFUL_NO_RETRY)
async def create_entry(ctx: TaskContext, input: CreateEntryInput) -> EntryDTO:
    return await create_entry_impl(ctx, input)
