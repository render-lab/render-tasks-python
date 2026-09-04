from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PG_RETRY
from .types import MigrateInput, MigrateResult


async def migrate_impl(
    ctx: TaskContext, input: MigrateInput, *, deps: Deps | None = None
) -> MigrateResult:
    async with dependencies(deps) as resolved:
        return await resolved.render_postgres.migrate(input)


@app.task(name="postgres.migrate", retry=PG_RETRY)
async def migrate(ctx: TaskContext, input: MigrateInput) -> MigrateResult:
    return await migrate_impl(ctx, input)
