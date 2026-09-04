from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import LinkIssuesInput, LinkIssuesResult


async def link_issues_impl(
    ctx: TaskContext, input: LinkIssuesInput, *, deps: Deps | None = None
) -> LinkIssuesResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.link_issues(input)


@app.task(name="jira.linkIssues", retry=JIRA_RETRY)
async def link_issues(ctx: TaskContext, input: LinkIssuesInput) -> LinkIssuesResult:
    return await link_issues_impl(ctx, input)
