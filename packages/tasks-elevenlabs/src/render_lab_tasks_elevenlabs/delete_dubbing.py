from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_READ_RETRY
from .types import DeleteDubbingInput, DeleteDubbingResult


async def delete_dubbing_impl(
    ctx: TaskContext, input: DeleteDubbingInput, *, deps: Deps | None = None
) -> DeleteDubbingResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.delete_dubbing(input)


@app.task(name="elevenlabs.deleteDubbing", retry=ELEVENLABS_READ_RETRY)
async def delete_dubbing(ctx: TaskContext, input: DeleteDubbingInput) -> DeleteDubbingResult:
    return await delete_dubbing_impl(ctx, input)
