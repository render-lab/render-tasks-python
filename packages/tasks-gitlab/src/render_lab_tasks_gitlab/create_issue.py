from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import CreateIssueInput, CreateIssueResult


async def create_issue_impl(
    ctx: TaskContext, input: CreateIssueInput, *, deps: Deps | None = None
) -> CreateIssueResult:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.create_issue(input)


@app.task(name="gitlab.createIssue", retry=GITLAB_RETRY)
async def create_issue(ctx: TaskContext, input: CreateIssueInput) -> CreateIssueResult:
    return await create_issue_impl(ctx, input)
