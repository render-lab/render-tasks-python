from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import IssueDetail, SearchIssuesInput


async def search_issues_impl(
    ctx: TaskContext, input: SearchIssuesInput, *, deps: Deps | None = None
) -> list[IssueDetail]:
    async with dependencies(deps) as resolved:
        return await resolved.linear.search_issues(input)


@app.task(name="linear.searchIssues", retry=LINEAR_RETRY)
async def search_issues(ctx: TaskContext, input: SearchIssuesInput) -> list[IssueDetail]:
    return await search_issues_impl(ctx, input)
