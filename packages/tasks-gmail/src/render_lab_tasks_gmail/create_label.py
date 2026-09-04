from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import CreateLabelInput, CreateLabelResult


async def create_label_impl(
    ctx: TaskContext, input: CreateLabelInput, *, deps: Deps | None = None
) -> CreateLabelResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.create_label(input)


@app.task(name="gmail.createLabel", retry=GMAIL_RETRY)
async def create_label(ctx: TaskContext, input: CreateLabelInput) -> CreateLabelResult:
    return await create_label_impl(ctx, input)
