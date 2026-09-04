from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import REPLICATE_NO_RETRY
from .types import UploadFileInput, UploadFileResult


async def upload_file_impl(
    ctx: TaskContext, input: UploadFileInput, *, deps: Deps | None = None
) -> UploadFileResult:
    async with dependencies(deps) as resolved:
        return await resolved.replicate.upload_file(input)


@app.task(name="replicate.uploadFile", retry=REPLICATE_NO_RETRY)
async def upload_file(ctx: TaskContext, input: UploadFileInput) -> UploadFileResult:
    return await upload_file_impl(ctx, input)
