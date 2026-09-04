from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import CreateIssueInput, IssueDTO


async def create_issue_impl(
    ctx: TaskContext, input: CreateIssueInput, *, deps: GitHubDeps | None = None
) -> IssueDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.create_issue(input)


@app.task(name="github.createIssue", retry=GITHUB_RETRY)
async def create_issue(ctx: TaskContext, input: CreateIssueInput) -> IssueDTO:
    return await create_issue_impl(ctx, input)
