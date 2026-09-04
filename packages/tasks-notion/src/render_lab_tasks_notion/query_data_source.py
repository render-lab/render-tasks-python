from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import QueryDataSourceInput, QueryDataSourceResult


async def query_data_source_impl(
    ctx: TaskContext, input: QueryDataSourceInput, *, deps: Deps | None = None
) -> QueryDataSourceResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.query_data_source(input)


@app.task(name="notion.queryDataSource", retry=NOTION_RETRY)
async def query_data_source(ctx: TaskContext, input: QueryDataSourceInput) -> QueryDataSourceResult:
    return await query_data_source_impl(ctx, input)
