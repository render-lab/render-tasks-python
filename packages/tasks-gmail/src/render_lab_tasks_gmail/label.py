from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import LabelInput, LabelResult


async def label_impl(
    ctx: TaskContext, input: LabelInput, *, deps: Deps | None = None
) -> LabelResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.label(input)


@app.task(name="gmail.label", retry=GMAIL_RETRY)
async def label(ctx: TaskContext, input: LabelInput) -> LabelResult:
    return await label_impl(ctx, input)
