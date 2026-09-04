from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_EXPORT_RETRY
from .types import AwaitExportInput, ExportResultDTO


async def await_export_impl(
    ctx: TaskContext, input: AwaitExportInput, *, deps: Deps | None = None
) -> ExportResultDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.await_export(input)


@app.task(name="posthog.awaitExport", retry=POSTHOG_EXPORT_RETRY)
async def await_export(ctx: TaskContext, input: AwaitExportInput) -> ExportResultDTO:
    return await await_export_impl(ctx, input)
