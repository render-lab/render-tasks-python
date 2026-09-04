from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import ListPRsInput, PullRequestDTO


async def list_prs_impl(
    ctx: TaskContext, input: ListPRsInput, *, deps: GitHubDeps | None = None
) -> list[PullRequestDTO]:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.list_prs(input)


@app.task(name="github.listPRs", retry=GITHUB_RETRY)
async def list_prs(ctx: TaskContext, input: ListPRsInput) -> list[PullRequestDTO]:
    return await list_prs_impl(ctx, input)
