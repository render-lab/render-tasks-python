from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LINEAR_RETRY
from .types import ListTeamsInput, TeamRef


async def list_teams_impl(
    ctx: TaskContext, input: ListTeamsInput, *, deps: Deps | None = None
) -> list[TeamRef]:
    async with dependencies(deps) as resolved:
        return await resolved.linear.list_teams(input)


@app.task(name="linear.listTeams", retry=LINEAR_RETRY)
async def list_teams(ctx: TaskContext, input: ListTeamsInput) -> list[TeamRef]:
    return await list_teams_impl(ctx, input)
