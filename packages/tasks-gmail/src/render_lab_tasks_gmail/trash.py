from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import TrashInput, TrashResult


async def trash_impl(
    ctx: TaskContext, input: TrashInput, *, deps: Deps | None = None
) -> TrashResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.trash(input)


@app.task(name="gmail.trash", retry=GMAIL_RETRY)
async def trash(ctx: TaskContext, input: TrashInput) -> TrashResult:
    return await trash_impl(ctx, input)
