from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import PROVISION_RETRY
from .types import PostgresDTO, ProvisionPostgresInput


async def provision_postgres_impl(
    ctx: TaskContext, input: ProvisionPostgresInput, *, deps: Deps | None = None
) -> PostgresDTO:
    async with dependencies(deps) as resolved:
        return await resolved.render.provision_postgres(input)


@app.task(name="render.provisionPostgres", retry=PROVISION_RETRY)
async def provision_postgres(ctx: TaskContext, input: ProvisionPostgresInput) -> PostgresDTO:
    return await provision_postgres_impl(ctx, input)
