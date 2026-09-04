from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import MergeResult, MergeWhenGreenInput


async def merge_when_green_impl(
    ctx: TaskContext, input: MergeWhenGreenInput, *, deps: Deps | None = None
) -> MergeResult:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.merge_when_green(input)


@app.task(name="gitlab.mergeWhenGreen", retry=GITLAB_RETRY)
async def merge_when_green(ctx: TaskContext, input: MergeWhenGreenInput) -> MergeResult:
    return await merge_when_green_impl(ctx, input)
