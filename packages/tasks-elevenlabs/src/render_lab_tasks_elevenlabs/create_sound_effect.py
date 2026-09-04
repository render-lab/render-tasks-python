from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import ELEVENLABS_NO_RETRY
from .types import CreateSoundEffectInput, CreateSoundEffectResult


async def create_sound_effect_impl(
    ctx: TaskContext, input: CreateSoundEffectInput, *, deps: Deps | None = None
) -> CreateSoundEffectResult:
    async with dependencies(deps) as resolved:
        return await resolved.elevenlabs.create_sound_effect(input)


@app.task(name="elevenlabs.createSoundEffect", retry=ELEVENLABS_NO_RETRY)
async def create_sound_effect(
    ctx: TaskContext, input: CreateSoundEffectInput
) -> CreateSoundEffectResult:
    return await create_sound_effect_impl(ctx, input)
