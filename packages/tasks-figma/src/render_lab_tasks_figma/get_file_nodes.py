from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIGMA_RETRY
from .types import GetFileNodesInput, GetFileNodesResult


async def get_file_nodes_impl(
    ctx: TaskContext, input: GetFileNodesInput, *, deps: Deps | None = None
) -> GetFileNodesResult:
    async with dependencies(deps) as resolved:
        return await resolved.figma.get_file_nodes(input)


@app.task(name="figma.getFileNodes", retry=FIGMA_RETRY)
async def get_file_nodes(ctx: TaskContext, input: GetFileNodesInput) -> GetFileNodesResult:
    return await get_file_nodes_impl(ctx, input)
