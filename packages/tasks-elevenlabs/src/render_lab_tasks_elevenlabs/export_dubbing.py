from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_READ_RETRY
from .types import ExportDubbingInput, ExportDubbingResult


async def export_dubbing_impl(
    ctx: TaskContext, input: ExportDubbingInput, *, deps: Deps | None = None
) -> ExportDubbingResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.export_dubbing(input)


@app.task(name="elevenlabs.exportDubbing", retry=ELEVENLABS_READ_RETRY)
async def export_dubbing(ctx: TaskContext, input: ExportDubbingInput) -> ExportDubbingResult:
    return await export_dubbing_impl(ctx, input)
