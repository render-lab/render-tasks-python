"""Dispatch one run from a cron job."""

from __future__ import annotations

import json
import os
from typing import cast

from .dispatch import render_dispatcher
from .types import CronResult, Json, WorkflowDispatcher


def parse_args(text: str | None) -> list[Json]:
    if not text:
        return [{}]

    def invalid(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    value = cast(Json, json.loads(text, parse_constant=invalid))
    # Reject overflow to infinity as well as named nonfinite constants.
    json.dumps(value, allow_nan=False)
    return value if isinstance(value, list) else [value]


async def run_cron(
    *,
    workflow_slug: str | None = None,
    task: str | None = None,
    args: list[Json] | None = None,
    dispatcher: WorkflowDispatcher | None = None,
    wait: bool = False,
    wait_timeout_ms: float = 300_000,
) -> CronResult:
    slug = workflow_slug if workflow_slug is not None else os.getenv("WORKFLOW_SLUG")
    if not slug:
        raise ValueError("run_cron: set WORKFLOW_SLUG or pass workflow_slug.")
    target = task if task is not None else os.getenv("CRON_TASK")
    if not target:
        raise ValueError("run_cron: set CRON_TASK or pass task.")
    inputs = args if args is not None else parse_args(os.getenv("CRON_INPUT"))
    dispatch = dispatcher if dispatcher is not None else render_dispatcher(slug=slug)
    if wait:
        result = await dispatch.run(target, inputs, wait_timeout_ms)
        out: CronResult = {"runId": result["runId"], "status": result["status"]}
        if "results" in result:
            out["results"] = result["results"]
        return out
    started = await dispatch.start(target, inputs)
    return {"runId": started["runId"], "status": "running"}
