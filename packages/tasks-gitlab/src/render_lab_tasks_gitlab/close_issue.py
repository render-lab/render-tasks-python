from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import CloseIssueInput, CloseIssueResult


async def close_issue_impl(
    ctx: TaskContext, input: CloseIssueInput, *, deps: Deps | None = None
) -> CloseIssueResult:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.close_issue(input)


@app.task(name="gitlab.closeIssue", retry=GITLAB_RETRY)
async def close_issue(ctx: TaskContext, input: CloseIssueInput) -> CloseIssueResult:
    return await close_issue_impl(ctx, input)
