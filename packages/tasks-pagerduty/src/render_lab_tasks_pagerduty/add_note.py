from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PD_RETRY
from .types import AddNoteInput, AddNoteResult


async def add_note_impl(
    ctx: TaskContext, input: AddNoteInput, *, deps: Deps | None = None
) -> AddNoteResult:
    async with dependencies(deps) as resolved:
        return await resolved.pagerduty.add_note(input)


@app.task(name="pagerduty.addNote", retry=PD_RETRY)
async def add_note(ctx: TaskContext, input: AddNoteInput) -> AddNoteResult:
    return await add_note_impl(ctx, input)
