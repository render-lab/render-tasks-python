from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import LabelThreadInput, LabelThreadResult


async def label_thread_impl(
    ctx: TaskContext, input: LabelThreadInput, *, deps: Deps | None = None
) -> LabelThreadResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.label_thread(input)


@app.task(name="gmail.labelThread", retry=GMAIL_RETRY)
async def label_thread(ctx: TaskContext, input: LabelThreadInput) -> LabelThreadResult:
    return await label_thread_impl(ctx, input)
