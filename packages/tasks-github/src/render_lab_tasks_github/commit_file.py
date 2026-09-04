from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CommitFileInput, CommitFileResult


async def commit_file_impl(
    ctx: TaskContext, input: CommitFileInput, *, deps: GitHubDeps | None = None
) -> CommitFileResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.commit_file(input)


@app.task(name="github.commitFile", retry=GITHUB_RETRY)
async def commit_file(ctx: TaskContext, input: CommitFileInput) -> CommitFileResult:
    return await commit_file_impl(ctx, input)
