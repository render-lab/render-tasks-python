from render import TaskContext

from ._app import app
from .client import Deps, dependencies
from .retry import BROWSERBASE_NO_RETRY
from .types import CaptureScreenshotInput, CaptureScreenshotResult


async def capture_screenshot_impl(
    ctx: TaskContext, input: CaptureScreenshotInput, *, deps: Deps | None = None
) -> CaptureScreenshotResult:
    async with dependencies(deps) as resolved:
        return await resolved.browserbase.capture_screenshot(input)


@app.task(name="browserbase.captureScreenshot", retry=BROWSERBASE_NO_RETRY)
async def capture_screenshot(
    ctx: TaskContext, input: CaptureScreenshotInput
) -> CaptureScreenshotResult:
    return await capture_screenshot_impl(ctx, input)
