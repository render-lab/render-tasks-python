"""Bounded cross-service dispatch using the Render SDK's public SSE iterator."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, cast

from .types import Json, RunOutcome, StartedRun

if TYPE_CHECKING:
    from render import RenderAsync
    from render.client.workflows import WorkflowsService


class RenderDispatcher:
    def __init__(self, slug: str, client: RenderAsync | None = None) -> None:
        self.slug = slug
        self._client = client

    @asynccontextmanager
    async def _service(self) -> AsyncIterator[WorkflowsService]:
        if self._client is not None:
            yield self._client.workflows
            return
        from render import RenderAsync

        client = RenderAsync()
        # The generated client owns its HTTP pool; close it after this dispatch.
        async with client.client.internal:
            yield client.workflows

    async def start(self, task: str, args: list[Json]) -> StartedRun:
        async with self._service() as service:
            started = await service.start_task(f"{self.slug}/{task}", args)
            return {"runId": started.id}

    async def run(self, task: str, args: list[Json], timeout_ms: float) -> RunOutcome:
        async with self._service() as service:
            started = await service.start_task(f"{self.slug}/{task}", args)
            stream = service.task_run_events([started.id])
            # aclosing's protocol is stronger than the SDK iterator annotation;
            # close the public async generator when it exposes aclose.
            try:
                async with asyncio.timeout(max(0, timeout_ms) / 1000) as deadline:
                    async for details in stream:
                        if details.id != started.id:
                            continue
                        status = str(details.status)
                        if status not in {"succeeded", "completed", "failed", "canceled"}:
                            continue
                        return {
                            "runId": started.id,
                            "status": status,
                            "results": cast(Json, details.results),
                            "timedOut": False,
                        }
                    raise RuntimeError("Workflow event stream ended before the run finished")
            except TimeoutError:
                if not deadline.expired():
                    raise
                return {"runId": started.id, "status": "running", "timedOut": True}
            finally:
                close = getattr(stream, "aclose", None)
                if close is not None:
                    await close()


def render_dispatcher(*, slug: str, client: RenderAsync | None = None) -> RenderDispatcher:
    return RenderDispatcher(slug, client)
