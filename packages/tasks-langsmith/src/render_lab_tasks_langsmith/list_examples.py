from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import ListExamplesInput, ListExamplesResult


async def list_examples_impl(
    ctx: TaskContext, input: ListExamplesInput, *, deps: Deps | None = None
) -> ListExamplesResult:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.list_examples(input)


@app.task(name="langsmith.listExamples", retry=LANGSMITH_RETRY)
async def list_examples(ctx: TaskContext, input: ListExamplesInput) -> ListExamplesResult:
    return await list_examples_impl(ctx, input)
