from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import UpsertByPropertyInput, UpsertByPropertyResult


async def upsert_by_property_impl(
    ctx: TaskContext, input: UpsertByPropertyInput, *, deps: Deps | None = None
) -> UpsertByPropertyResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.upsert_by_property(input)


@app.task(name="notion.upsertByProperty", retry=NOTION_RETRY)
async def upsert_by_property(
    ctx: TaskContext, input: UpsertByPropertyInput
) -> UpsertByPropertyResult:
    return await upsert_by_property_impl(ctx, input)
