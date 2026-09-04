from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import EXA_READ_RETRY
from .types import AnswerInput, AnswerResult


async def answer_impl(
    ctx: TaskContext, input: AnswerInput, *, deps: Deps | None = None
) -> AnswerResult:
    async with dependencies(deps) as resolved:
        return await resolved.exa.answer(input)


@app.task(name="exa.answer", retry=EXA_READ_RETRY)
async def answer(ctx: TaskContext, input: AnswerInput) -> AnswerResult:
    return await answer_impl(ctx, input)
