from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import IssueDTO, UpdateIssueInput


async def update_issue_impl(
    ctx: TaskContext, input: UpdateIssueInput, *, deps: GitHubDeps | None = None
) -> IssueDTO:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.update_issue(input)


@app.task(name="github.updateIssue", retry=GITHUB_RETRY)
async def update_issue(ctx: TaskContext, input: UpdateIssueInput) -> IssueDTO:
    return await update_issue_impl(ctx, input)
