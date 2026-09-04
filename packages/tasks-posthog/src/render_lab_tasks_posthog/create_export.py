from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import CreateExportInput, ExportRunDTO


async def create_export_impl(
    ctx: TaskContext, input: CreateExportInput, *, deps: Deps | None = None
) -> ExportRunDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.create_export(input)


@app.task(name="posthog.createExport", retry=POSTHOG_NO_RETRY)
async def create_export(ctx: TaskContext, input: CreateExportInput) -> ExportRunDTO:
    return await create_export_impl(ctx, input)
