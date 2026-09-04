from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import CreateDubbingInput, CreateDubbingResult


async def create_dubbing_impl(
    ctx: TaskContext, input: CreateDubbingInput, *, deps: Deps | None = None
) -> CreateDubbingResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.create_dubbing(input)


@app.task(name="elevenlabs.createDubbing", retry=ELEVENLABS_NO_RETRY)
async def create_dubbing(ctx: TaskContext, input: CreateDubbingInput) -> CreateDubbingResult:
    return await create_dubbing_impl(ctx, input)
