from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import CLOUDINARY_NO_RETRY
from .types import GenerateDerivativesInput, GenerateDerivativesResult


async def generate_derivatives_impl(
    ctx: TaskContext, input: GenerateDerivativesInput, *, deps: Deps | None = None
) -> GenerateDerivativesResult:
    async with dependencies(deps) as resolved:
        return await resolved.cloudinary.generate_derivatives(input)


@app.task(name="cloudinary.generateDerivatives", retry=CLOUDINARY_NO_RETRY)
async def generate_derivatives(
    ctx: TaskContext, input: GenerateDerivativesInput
) -> GenerateDerivativesResult:
    return await generate_derivatives_impl(ctx, input)
