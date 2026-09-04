from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import GMAIL_RETRY
from .types import ListLabelsResult


async def list_labels_impl(ctx: TaskContext, *, deps: Deps | None = None) -> ListLabelsResult:
    async with dependencies(deps) as resolved:
        return await resolved.gmail.list_labels({})


@app.task(name="gmail.listLabels", retry=GMAIL_RETRY)
async def list_labels(ctx: TaskContext) -> ListLabelsResult:
    return await list_labels_impl(ctx)
