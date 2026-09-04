from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CONTENTFUL_RETRY
from .types import ContentTypeCollection, GetContentTypesInput


async def get_content_types_impl(
    ctx: TaskContext, input: GetContentTypesInput, *, deps: Deps | None = None
) -> ContentTypeCollection:
    async with dependencies(deps) as resolved:
        return await resolved.contentful.get_content_types(input)


@app.task(name="contentful.getContentTypes", retry=CONTENTFUL_RETRY)
async def get_content_types(ctx: TaskContext, input: GetContentTypesInput) -> ContentTypeCollection:
    return await get_content_types_impl(ctx, input)
