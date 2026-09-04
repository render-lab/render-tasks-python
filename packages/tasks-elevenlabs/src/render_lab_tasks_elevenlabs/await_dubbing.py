from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_AWAIT_DUBBING_RETRY
from .types import AwaitDubbingInput, AwaitDubbingResult


async def await_dubbing_impl(
    ctx: TaskContext, input: AwaitDubbingInput, *, deps: Deps | None = None
) -> AwaitDubbingResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.await_dubbing(input)


@app.task(name="elevenlabs.awaitDubbing", retry=ELEVENLABS_AWAIT_DUBBING_RETRY)
async def await_dubbing(ctx: TaskContext, input: AwaitDubbingInput) -> AwaitDubbingResult:
    return await await_dubbing_impl(ctx, input)
