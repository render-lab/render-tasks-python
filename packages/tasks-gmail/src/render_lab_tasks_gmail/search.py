from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import GmailMessage, SearchInput


async def search_impl(
    ctx: TaskContext, input: SearchInput, *, deps: Deps | None = None
) -> list[GmailMessage]:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.search(input)


@app.task(name="gmail.search", retry=GMAIL_RETRY)
async def search(ctx: TaskContext, input: SearchInput) -> list[GmailMessage]:
    return await search_impl(ctx, input)
