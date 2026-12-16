from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_NO_RETRY
from .types import ForwardInput, ThreadReplyResult


async def forward_impl(
    ctx: TaskContext, input: ForwardInput, *, deps: Deps | None = None
) -> ThreadReplyResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.forward(input)


@app.task(name="gmail.forward", retry=GMAIL_NO_RETRY)
async def forward(ctx: TaskContext, input: ForwardInput) -> ThreadReplyResult:
    return await forward_impl(ctx, input)
