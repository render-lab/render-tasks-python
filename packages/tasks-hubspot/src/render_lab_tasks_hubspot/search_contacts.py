from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HUBSPOT_RETRY
from .types import SearchContactsInput, SearchContactsResult


async def search_contacts_impl(
    ctx: TaskContext, input: SearchContactsInput, *, deps: Deps | None = None
) -> SearchContactsResult:
    async with dependencies(deps) as resolved:
        return await resolved.hubspot.search_contacts(input)


@app.task(name="hubspot.searchContacts", retry=HUBSPOT_RETRY)
async def search_contacts(ctx: TaskContext, input: SearchContactsInput) -> SearchContactsResult:
    return await search_contacts_impl(ctx, input)
