from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaComponent, GetComponentsInput


async def get_components_impl(
    ctx: TaskContext, input: GetComponentsInput, *, deps: Deps | None = None
) -> list[FigmaComponent]:
    async with dependencies(deps) as resolved:
        return await resolved.figma.get_components(input)


@app.task(name="figma.getComponents", retry=FIGMA_RETRY)
async def get_components(ctx: TaskContext, input: GetComponentsInput) -> list[FigmaComponent]:
    return await get_components_impl(ctx, input)
