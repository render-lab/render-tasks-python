from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import POSTHOG_NO_RETRY
from .types import AnnotationDTO, CreateAnnotationInput


async def create_annotation_impl(
    ctx: TaskContext, input: CreateAnnotationInput, *, deps: Deps | None = None
) -> AnnotationDTO:
    async with dependencies(deps) as resolved:
        return await resolved.posthog.create_annotation(input)


@app.task(name="posthog.createAnnotation", retry=POSTHOG_NO_RETRY)
async def create_annotation(ctx: TaskContext, input: CreateAnnotationInput) -> AnnotationDTO:
    return await create_annotation_impl(ctx, input)
