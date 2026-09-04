from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import CreateMergeRequestInput, MergeRequest


async def create_merge_request_impl(
    ctx: TaskContext, input: CreateMergeRequestInput, *, deps: Deps | None = None
) -> MergeRequest:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.create_merge_request(input)


@app.task(name="gitlab.createMergeRequest", retry=GITLAB_RETRY)
async def create_merge_request(ctx: TaskContext, input: CreateMergeRequestInput) -> MergeRequest:
    return await create_merge_request_impl(ctx, input)
