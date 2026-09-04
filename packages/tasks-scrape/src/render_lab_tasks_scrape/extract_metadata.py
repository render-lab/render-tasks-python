from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import FetchInput, MetadataResult


async def extract_metadata_impl(
    ctx: TaskContext, input: FetchInput, *, deps: Deps | None = None
) -> MetadataResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.extract_metadata(input)


@app.task(name="scrape.extractMetadata", retry=SCRAPE_RETRY)
async def extract_metadata(ctx: TaskContext, input: FetchInput) -> MetadataResult:
    return await extract_metadata_impl(ctx, input)
