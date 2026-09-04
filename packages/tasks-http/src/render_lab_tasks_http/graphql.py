from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import HTTP_RETRY
from .types import GraphqlInput, GraphqlResult


async def graphql_impl(
    ctx: TaskContext, input: GraphqlInput, *, deps: Deps | None = None
) -> GraphqlResult:
    async with dependencies(deps) as resolved:
        return await resolved.http.graphql(input)


@app.task(name="http.graphql", retry=HTTP_RETRY)
async def graphql(ctx: TaskContext, input: GraphqlInput) -> GraphqlResult:
    return await graphql_impl(ctx, input)
