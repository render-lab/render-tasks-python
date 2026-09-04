from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_AWAIT_RETRY
from .types import AwaitExtractInput, ExtractResult


async def await_extract_impl(
    ctx: TaskContext, input: AwaitExtractInput, *, deps: Deps | None = None
) -> ExtractResult:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.await_extract(input)


@app.task(name="firecrawl.awaitExtract", retry=FIRECRAWL_AWAIT_RETRY)
async def await_extract(ctx: TaskContext, input: AwaitExtractInput) -> ExtractResult:
    return await await_extract_impl(ctx, input)
