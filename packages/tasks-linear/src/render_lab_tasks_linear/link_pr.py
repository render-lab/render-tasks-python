from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import LinkPRInput, LinkPRResult


async def link_pr_impl(
    ctx: TaskContext, input: LinkPRInput, *, deps: Deps | None = None
) -> LinkPRResult:
    async with dependencies(deps) as resolved:
        return await resolved.linear.link_pr(input)


@app.task(name="linear.linkPR", retry=LINEAR_RETRY)
async def link_pr(ctx: TaskContext, input: LinkPRInput) -> LinkPRResult:
    return await link_pr_impl(ctx, input)
