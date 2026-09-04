from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CommitFilesInput, CommitFilesResult


async def commit_files_impl(
    ctx: TaskContext, input: CommitFilesInput, *, deps: GitHubDeps | None = None
) -> CommitFilesResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.commit_files(input)


@app.task(name="github.commitFiles", retry=GITHUB_RETRY)
async def commit_files(ctx: TaskContext, input: CommitFilesInput) -> CommitFilesResult:
    return await commit_files_impl(ctx, input)
