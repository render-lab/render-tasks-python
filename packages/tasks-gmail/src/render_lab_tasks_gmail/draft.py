from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import DraftInput, DraftResult


async def draft_impl(
    ctx: TaskContext, input: DraftInput, *, deps: Deps | None = None
) -> DraftResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.draft(input)


@app.task(name="gmail.draft", retry=GMAIL_RETRY)
async def draft(ctx: TaskContext, input: DraftInput) -> DraftResult:
    return await draft_impl(ctx, input)
