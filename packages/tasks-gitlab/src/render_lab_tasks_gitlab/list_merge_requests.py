from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import ListMergeRequestsInput, MergeRequest


async def list_merge_requests_impl(
    ctx: TaskContext, input: ListMergeRequestsInput, *, deps: Deps | None = None
) -> list[MergeRequest]:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.list_merge_requests(input)


@app.task(name="gitlab.listMergeRequests", retry=GITLAB_RETRY)
async def list_merge_requests(
    ctx: TaskContext, input: ListMergeRequestsInput
) -> list[MergeRequest]:
    return await list_merge_requests_impl(ctx, input)
