from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_NO_RETRY
from .types import SendInput, SendResult


async def send_impl(ctx: TaskContext, input: SendInput, *, deps: Deps | None = None) -> SendResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.send(input)


@app.task(name="gmail.send", retry=GMAIL_NO_RETRY)
async def send(ctx: TaskContext, input: SendInput) -> SendResult:
    return await send_impl(ctx, input)
