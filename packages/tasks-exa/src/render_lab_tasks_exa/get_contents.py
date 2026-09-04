from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_READ_RETRY
from .types import ContentsResult, GetContentsInput


async def get_contents_impl(
    ctx: TaskContext, input: GetContentsInput, *, deps: Deps | None = None
) -> ContentsResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.get_contents(input)


@app.task(name="exa.getContents", retry=EXA_READ_RETRY)
async def get_contents(ctx: TaskContext, input: GetContentsInput) -> ContentsResult:
    return await get_contents_impl(ctx, input)
