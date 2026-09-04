from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import ListTreeInput, ListTreeResult


async def list_tree_impl(
    ctx: TaskContext, input: ListTreeInput, *, deps: GitHubDeps | None = None
) -> ListTreeResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.list_tree(input)


@app.task(name="github.listTree", retry=GITHUB_RETRY)
async def list_tree(ctx: TaskContext, input: ListTreeInput) -> ListTreeResult:
    return await list_tree_impl(ctx, input)
