from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_READ_RETRY
from .types import ListWebsetItemsInput, WebsetItemsPage


async def list_webset_items_impl(
    ctx: TaskContext, input: ListWebsetItemsInput, *, deps: Deps | None = None
) -> WebsetItemsPage:
    async with dependencies(deps) as resolved:
        return await resolved.exa.list_webset_items(input)


@app.task(name="exa.listWebsetItems", retry=EXA_READ_RETRY)
async def list_webset_items(ctx: TaskContext, input: ListWebsetItemsInput) -> WebsetItemsPage:
    return await list_webset_items_impl(ctx, input)
