from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import FileContentsDTO, GetFileContentsInput


async def get_file_contents_impl(
    ctx: TaskContext, input: GetFileContentsInput, *, deps: GitHubDeps | None = None
) -> FileContentsDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.get_file_contents(input)


@app.task(name="github.getFileContents", retry=GITHUB_RETRY)
async def get_file_contents(ctx: TaskContext, input: GetFileContentsInput) -> FileContentsDTO:
    return await get_file_contents_impl(ctx, input)
