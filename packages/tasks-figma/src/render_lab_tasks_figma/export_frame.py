from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import ExportFrameInput, ExportFrameResult


async def export_frame_impl(
    ctx: TaskContext, input: ExportFrameInput, *, deps: Deps | None = None
) -> ExportFrameResult:
    async with dependencies(deps) as resolved:
        return await resolved.figma.export_frame(input)


@app.task(name="figma.exportFrame", retry=FIGMA_RETRY)
async def export_frame(ctx: TaskContext, input: ExportFrameInput) -> ExportFrameResult:
    return await export_frame_impl(ctx, input)
