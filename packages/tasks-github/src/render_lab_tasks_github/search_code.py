from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CodeHitDTO, SearchCodeInput


async def search_code_impl(
    ctx: TaskContext, input: SearchCodeInput, *, deps: GitHubDeps | None = None
) -> list[CodeHitDTO]:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.search_code(input)


@app.task(name="github.searchCode", retry=GITHUB_RETRY)
async def search_code(ctx: TaskContext, input: SearchCodeInput) -> list[CodeHitDTO]:
    return await search_code_impl(ctx, input)
