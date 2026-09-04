from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import GetIssueInput, IssueDTO


async def get_issue_impl(
    ctx: TaskContext, input: GetIssueInput, *, deps: GitHubDeps | None = None
) -> IssueDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.get_issue(input)


@app.task(name="github.getIssue", retry=GITHUB_RETRY)
async def get_issue(ctx: TaskContext, input: GetIssueInput) -> IssueDTO:
    return await get_issue_impl(ctx, input)
