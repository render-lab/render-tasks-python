from render import TaskContext

from ._app import app
from .client import GitHubDeps, github_dependencies
from .retry import GITHUB_RETRY
from .types import DispatchResult, DispatchWorkflowInput


async def dispatch_workflow_impl(
    ctx: TaskContext, input: DispatchWorkflowInput, *, deps: GitHubDeps | None = None
) -> DispatchResult:
    async with github_dependencies(deps) as resolved:
        return await resolved.github.dispatch_workflow(input)


@app.task(name="github.dispatchWorkflow", retry=GITHUB_RETRY)
async def dispatch_workflow(ctx: TaskContext, input: DispatchWorkflowInput) -> DispatchResult:
    return await dispatch_workflow_impl(ctx, input)
