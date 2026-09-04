from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import IssueRef, ListCycleIssuesInput


async def list_cycle_issues_impl(
    ctx: TaskContext, input: ListCycleIssuesInput, *, deps: Deps | None = None
) -> list[IssueRef]:
    async with dependencies(deps) as resolved:
        return await resolved.linear.list_cycle_issues(input)


@app.task(name="linear.listCycleIssues", retry=LINEAR_RETRY)
async def list_cycle_issues(ctx: TaskContext, input: ListCycleIssuesInput) -> list[IssueRef]:
    return await list_cycle_issues_impl(ctx, input)
