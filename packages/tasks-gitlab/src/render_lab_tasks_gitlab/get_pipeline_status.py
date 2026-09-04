from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import GetPipelineStatusInput, Pipeline


async def get_pipeline_status_impl(
    ctx: TaskContext, input: GetPipelineStatusInput, *, deps: Deps | None = None
) -> Pipeline:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.get_pipeline_status(input)


@app.task(name="gitlab.getPipelineStatus", retry=GITLAB_RETRY)
async def get_pipeline_status(ctx: TaskContext, input: GetPipelineStatusInput) -> Pipeline:
    return await get_pipeline_status_impl(ctx, input)
