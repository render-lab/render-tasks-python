from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import GetIssueInput, Issue


async def get_issue_impl(
    ctx: TaskContext, input: GetIssueInput, *, deps: Deps | None = None
) -> Issue:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.get_issue(input)


@app.task(name="gitlab.getIssue", retry=GITLAB_RETRY)
async def get_issue(ctx: TaskContext, input: GetIssueInput) -> Issue:
    return await get_issue_impl(ctx, input)
