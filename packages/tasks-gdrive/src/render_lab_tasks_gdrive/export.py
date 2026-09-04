from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GDRIVE_RETRY
from .types import ExportInput, ExportResult


async def export_impl(
    ctx: TaskContext, input: ExportInput, *, deps: Deps | None = None
) -> ExportResult:
    async with dependencies(deps) as resolved:
        return await resolved.gdrive.export(input)


@app.task(name="gdrive.export", retry=GDRIVE_RETRY)
async def export(ctx: TaskContext, input: ExportInput) -> ExportResult:
    return await export_impl(ctx, input)
