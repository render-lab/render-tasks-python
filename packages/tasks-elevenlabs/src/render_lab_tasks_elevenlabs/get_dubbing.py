from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_READ_RETRY
from .types import GetDubbingInput, GetDubbingResult


async def get_dubbing_impl(
    ctx: TaskContext, input: GetDubbingInput, *, deps: Deps | None = None
) -> GetDubbingResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.get_dubbing(input)


@app.task(name="elevenlabs.getDubbing", retry=ELEVENLABS_READ_RETRY)
async def get_dubbing(ctx: TaskContext, input: GetDubbingInput) -> GetDubbingResult:
    return await get_dubbing_impl(ctx, input)
