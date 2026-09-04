from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_NO_RETRY
from .types import EntryDTO, PublishEntryInput


async def publish_entry_impl(
    ctx: TaskContext, input: PublishEntryInput, *, deps: Deps | None = None
) -> EntryDTO:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.publish_entry(input)


@app.task(name="contentful.publishEntry", retry=CONTENTFUL_NO_RETRY)
async def publish_entry(ctx: TaskContext, input: PublishEntryInput) -> EntryDTO:
    return await publish_entry_impl(ctx, input)
