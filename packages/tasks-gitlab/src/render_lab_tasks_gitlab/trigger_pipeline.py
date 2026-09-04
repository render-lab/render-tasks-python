from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GITLAB_RETRY
from .types import Pipeline, TriggerPipelineInput


async def trigger_pipeline_impl(
    ctx: TaskContext, input: TriggerPipelineInput, *, deps: Deps | None = None
) -> Pipeline:
    async with dependencies(deps) as resolved:
        return await resolved.gitlab.trigger_pipeline(input)


@app.task(name="gitlab.triggerPipeline", retry=GITLAB_RETRY)
async def trigger_pipeline(ctx: TaskContext, input: TriggerPipelineInput) -> Pipeline:
    return await trigger_pipeline_impl(ctx, input)
