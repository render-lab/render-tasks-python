from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import PageDTO, QueryDatabaseInput


async def query_database_impl(
    ctx: TaskContext, input: QueryDatabaseInput, *, deps: Deps | None = None
) -> list[PageDTO]:
    async with dependencies(deps) as resolved:
        return await resolved.notion.query_database(input)


@app.task(name="notion.queryDatabase", retry=NOTION_RETRY)
async def query_database(ctx: TaskContext, input: QueryDatabaseInput) -> list[PageDTO]:
    return await query_database_impl(ctx, input)
