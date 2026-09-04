from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_NO_RETRY
from .types import CheckVerificationInput, Verification


async def check_verification_impl(
    ctx: TaskContext, input: CheckVerificationInput, *, deps: Deps | None = None
) -> Verification:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.check_verification(input)


@app.task(name="twilio.checkVerification", retry=TWILIO_NO_RETRY)
async def check_verification(ctx: TaskContext, input: CheckVerificationInput) -> Verification:
    return await check_verification_impl(ctx, input)
