from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import LANGSMITH_RETRY
from .types import UpsertExamplesInput, UpsertExamplesResult


async def upsert_examples_impl(
    ctx: TaskContext, input: UpsertExamplesInput, *, deps: Deps | None = None
) -> UpsertExamplesResult:
    async with dependencies(deps) as resolved:
        return await resolved.langsmith.upsert_examples(input)


@app.task(name="langsmith.upsertExamples", retry=LANGSMITH_RETRY)
async def upsert_examples(ctx: TaskContext, input: UpsertExamplesInput) -> UpsertExamplesResult:
    return await upsert_examples_impl(ctx, input)
