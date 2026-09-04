from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import TWILIO_NO_RETRY
from .types import StartVerificationInput, Verification


async def start_verification_impl(
    ctx: TaskContext, input: StartVerificationInput, *, deps: Deps | None = None
) -> Verification:
    async with dependencies(deps) as resolved:
        return await resolved.twilio.start_verification(input)


@app.task(name="twilio.startVerification", retry=TWILIO_NO_RETRY)
async def start_verification(ctx: TaskContext, input: StartVerificationInput) -> Verification:
    return await start_verification_impl(ctx, input)
