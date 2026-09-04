from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_NO_RETRY
from .types import UploadFilesInput, UploadFilesResult


async def upload_files_impl(
    ctx: TaskContext, input: UploadFilesInput, *, deps: Deps | None = None
) -> UploadFilesResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.upload_files(input)


@app.task(name="browserbase.uploadFiles", retry=BROWSERBASE_NO_RETRY)
async def upload_files(ctx: TaskContext, input: UploadFilesInput) -> UploadFilesResult:
    return await upload_files_impl(ctx, input)
