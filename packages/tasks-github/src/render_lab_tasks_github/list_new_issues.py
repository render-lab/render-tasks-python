from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies, parse_repo
from .retry import GITHUB_RETRY
from .types import IssueDTO, ListNewIssuesInput


async def list_new_issues_impl(
    ctx: TaskContext, input: ListNewIssuesInput, *, deps: GitHubDeps | None = None
) -> list[IssueDTO]:
    """List open issues newest first, filtering PRs before applying the limit."""
    owner, repo = parse_repo(input["repo"])
    limit = input.get("limit")
    if limit is None:
        limit = 50
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    if limit == 0:
        return []
    async with github_dependencies(deps) as resolved:
        return await resolved.github.list_issues(owner, repo, input.get("sinceISO"), limit)


@app.task(name="github.listNewIssues", retry=GITHUB_RETRY)
async def list_new_issues(ctx: TaskContext, input: ListNewIssuesInput) -> list[IssueDTO]:
    return await list_new_issues_impl(ctx, input)
