from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import EntryDTO, UnpublishEntryInput


async def unpublish_entry_impl(
    ctx: TaskContext, input: UnpublishEntryInput, *, deps: Deps | None = None
) -> EntryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.unpublish_entry(input)


@app.task(name="contentful.unpublishEntry", retry=CONTENTFUL_NO_RETRY)
async def unpublish_entry(ctx: TaskContext, input: UnpublishEntryInput) -> EntryDTO:
    return await unpublish_entry_impl(ctx, input)
