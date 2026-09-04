from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaFile, GetFileInput


async def get_file_impl(
    ctx: TaskContext, input: GetFileInput, *, deps: Deps | None = None
) -> FigmaFile:
    async with dependencies(deps) as resolved:
        return await resolved.figma.get_file(input)


@app.task(name="figma.getFile", retry=FIGMA_RETRY)
async def get_file(ctx: TaskContext, input: GetFileInput) -> FigmaFile:
    return await get_file_impl(ctx, input)
