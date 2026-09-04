from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import NOTION_RETRY
from .types import PageToMarkdownInput, PageToMarkdownResult


async def page_to_markdown_impl(
    ctx: TaskContext, input: PageToMarkdownInput, *, deps: Deps | None = None
) -> PageToMarkdownResult:
    async with dependencies(deps) as resolved:
        return await resolved.notion.page_to_markdown(input)


@app.task(name="notion.pageToMarkdown", retry=NOTION_RETRY)
async def page_to_markdown(ctx: TaskContext, input: PageToMarkdownInput) -> PageToMarkdownResult:
    return await page_to_markdown_impl(ctx, input)
