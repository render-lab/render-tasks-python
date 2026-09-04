from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BRAINTRUST_RETRY
from .types import AddFeedbackInput, AddFeedbackResult


async def add_feedback_impl(
    ctx: TaskContext, input: AddFeedbackInput, *, deps: Deps | None = None
) -> AddFeedbackResult:
    async with dependencies(deps) as resolved:
        return await resolved.braintrust.add_feedback(input)


@app.task(name="braintrust.addFeedback", retry=BRAINTRUST_RETRY)
async def add_feedback(ctx: TaskContext, input: AddFeedbackInput) -> AddFeedbackResult:
    return await add_feedback_impl(ctx, input)
