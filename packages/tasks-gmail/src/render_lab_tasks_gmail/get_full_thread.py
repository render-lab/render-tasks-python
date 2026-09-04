from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import GetFullThreadInput, GmailFullThread


async def get_full_thread_impl(
    ctx: TaskContext, input: GetFullThreadInput, *, deps: Deps | None = None
) -> GmailFullThread:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.get_full_thread(input)


@app.task(name="gmail.getFullThread", retry=GMAIL_RETRY)
async def get_full_thread(ctx: TaskContext, input: GetFullThreadInput) -> GmailFullThread:
    return await get_full_thread_impl(ctx, input)
