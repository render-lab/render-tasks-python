from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import JIRA_RETRY
from .types import CreateIssueInput, CreateIssueResult


async def create_issue_impl(
    ctx: TaskContext, input: CreateIssueInput, *, deps: Deps | None = None
) -> CreateIssueResult:
    async with dependencies(deps) as resolved:
        return await resolved.jira.create_issue(input)


@app.task(name="jira.createIssue", retry=JIRA_RETRY)
async def create_issue(ctx: TaskContext, input: CreateIssueInput) -> CreateIssueResult:
    return await create_issue_impl(ctx, input)
