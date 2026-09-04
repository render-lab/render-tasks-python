from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import PageDTO, UpdatePropertiesInput


async def update_properties_impl(
    ctx: TaskContext, input: UpdatePropertiesInput, *, deps: Deps | None = None
) -> PageDTO:
    async with dependencies(deps) as resolved:
        return await resolved.notion.update_properties(input)


@app.task(name="notion.updateProperties", retry=NOTION_RETRY)
async def update_properties(ctx: TaskContext, input: UpdatePropertiesInput) -> PageDTO:
    return await update_properties_impl(ctx, input)
