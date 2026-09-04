from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import FigmaVersion, GetVersionsInput


async def get_versions_impl(
    ctx: TaskContext, input: GetVersionsInput, *, deps: Deps | None = None
) -> list[FigmaVersion]:
    async with dependencies(deps) as resolved:
        return await resolved.figma.get_versions(input)


@app.task(name="figma.getVersions", retry=FIGMA_RETRY)
async def get_versions(ctx: TaskContext, input: GetVersionsInput) -> list[FigmaVersion]:
    return await get_versions_impl(ctx, input)
