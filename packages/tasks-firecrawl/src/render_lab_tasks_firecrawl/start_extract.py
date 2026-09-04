from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import FIRECRAWL_TRIGGER_RETRY
from .types import ExtractJobRef, StartExtractInput


async def start_extract_impl(
    ctx: TaskContext, input: StartExtractInput, *, deps: Deps | None = None
) -> ExtractJobRef:
    async with dependencies(deps) as resolved:
        return await resolved.firecrawl.start_extract(input)


@app.task(name="firecrawl.startExtract", retry=FIRECRAWL_TRIGGER_RETRY)
async def start_extract(ctx: TaskContext, input: StartExtractInput) -> ExtractJobRef:
    return await start_extract_impl(ctx, input)
