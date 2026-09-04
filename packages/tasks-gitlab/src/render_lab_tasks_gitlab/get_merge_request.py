from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import GetMergeRequestInput, MergeRequest


async def get_merge_request_impl(
    ctx: TaskContext, input: GetMergeRequestInput, *, deps: Deps | None = None
) -> MergeRequest:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.get_merge_request(input)


@app.task(name="gitlab.getMergeRequest", retry=GITLAB_RETRY)
async def get_merge_request(ctx: TaskContext, input: GetMergeRequestInput) -> MergeRequest:
    return await get_merge_request_impl(ctx, input)
