from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import SCRAPE_RETRY
from .types import FetchInput, ToMarkdownResult


async def to_markdown_impl(
    ctx: TaskContext, input: FetchInput, *, deps: Deps | None = None
) -> ToMarkdownResult:
    async with dependencies(deps) as resolved:
        return await resolved.scrape.to_markdown(input)


@app.task(name="scrape.toMarkdown", retry=SCRAPE_RETRY)
async def to_markdown(ctx: TaskContext, input: FetchInput) -> ToMarkdownResult:
    return await to_markdown_impl(ctx, input)
