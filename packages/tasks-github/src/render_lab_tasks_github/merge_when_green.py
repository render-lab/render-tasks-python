from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import MergeResult, MergeWhenGreenInput


async def merge_when_green_impl(
    ctx: TaskContext, input: MergeWhenGreenInput, *, deps: GitHubDeps | None = None
) -> MergeResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.merge_when_green(input)


@app.task(name="github.mergeWhenGreen", retry=GITHUB_RETRY)
async def merge_when_green(ctx: TaskContext, input: MergeWhenGreenInput) -> MergeResult:
    return await merge_when_green_impl(ctx, input)
