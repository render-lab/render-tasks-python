from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaStyle, GetStylesInput


async def get_styles_impl(
    ctx: TaskContext, input: GetStylesInput, *, deps: Deps | None = None
) -> list[FigmaStyle]:
    async with dependencies(deps) as resolved:
        return await resolved.figma.get_styles(input)


@app.task(name="figma.getStyles", retry=FIGMA_RETRY)
async def get_styles(ctx: TaskContext, input: GetStylesInput) -> list[FigmaStyle]:
    return await get_styles_impl(ctx, input)
