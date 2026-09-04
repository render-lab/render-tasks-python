from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import GetThreadInput, GmailThread


async def get_thread_impl(
    ctx: TaskContext, input: GetThreadInput, *, deps: Deps | None = None
) -> GmailThread:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.get_thread(input)


@app.task(name="gmail.getThread", retry=GMAIL_RETRY)
async def get_thread(ctx: TaskContext, input: GetThreadInput) -> GmailThread:
    return await get_thread_impl(ctx, input)
