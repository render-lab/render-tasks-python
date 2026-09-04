from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import CreateDatabaseInput, CreateDatabaseResult


async def create_database_impl(
    ctx: TaskContext, input: CreateDatabaseInput, *, deps: Deps | None = None
) -> CreateDatabaseResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.create_database(input)


@app.task(name="notion.createDatabase", retry=NOTION_RETRY)
async def create_database(ctx: TaskContext, input: CreateDatabaseInput) -> CreateDatabaseResult:
    return await create_database_impl(ctx, input)
