"""Read and aggregate a cost ledger without dispatching provider calls."""

import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Protocol

from render import TaskContext

from ._app import app
from .retry import LLM_RETRY
from .types import CostReportInput, CostReportLine, CostReportResult, CostReportResultTotals


class CostReadPort(Protocol):
    async def list_range(self, key: str) -> list[str]: ...
    async def delete(self, keys: list[str]) -> int: ...


@dataclass(frozen=True)
class CostReportDeps:
    cost_ledger: CostReadPort | None = None


@asynccontextmanager
async def read_port(deps: CostReportDeps | None) -> AsyncIterator[CostReadPort]:
    if deps and deps.cost_ledger:
        yield deps.cost_ledger
        return
    url = os.environ.get("REDIS_URL")
    if not url:
        raise ValueError(
            "REDIS_URL is required to read a cost ledger, or inject a cost-ledger port"
        )
    from redis.asyncio import Redis
    from redis.asyncio.retry import Retry
    from redis.backoff import NoBackoff

    client = Redis.from_url(
        url,
        decode_responses=True,
        socket_timeout=10,
        socket_connect_timeout=10,
        retry=Retry(NoBackoff(), 0),
        retry_on_timeout=False,
    )

    class Reader:
        async def list_range(self, key: str) -> list[str]:
            return list(await client.lrange(key, 0, -1))

        async def delete(self, keys: list[str]) -> int:
            return int(await client.delete(*keys))

    try:
        yield Reader()
    finally:
        await client.aclose()


async def cost_report_impl(
    ctx: TaskContext, input: CostReportInput, *, deps: CostReportDeps | None = None
) -> CostReportResult:
    async with read_port(deps) as port:
        key = "llm:cost:" + input["ledger"]
        records = await port.list_range(key)
        grouped: dict[tuple[str, str], CostReportLine] = {}
        skipped = 0
        for item in records:
            try:
                record = json.loads(item)
            except ValueError:
                skipped += 1
                continue
            if (
                not isinstance(record, dict)
                or not isinstance(record.get("task"), str)
                or not isinstance(record.get("model"), str)
            ):
                skipped += 1
                continue
            group = (record["task"], record["model"])
            line = grouped.setdefault(
                group,
                {
                    "task": group[0],
                    "model": group[1],
                    "calls": 0,
                    "inputTokens": 0,
                    "outputTokens": 0,
                },
            )
            line["calls"] += 1
            line["inputTokens"] += record.get("inputTokens") or 0
            line["outputTokens"] += record.get("outputTokens") or 0
            if "estimatedCostUsd" in record:
                line["estimatedCostUsd"] = line.get("estimatedCostUsd", 0) + (
                    record["estimatedCostUsd"] or 0
                )
        if skipped:
            logging.getLogger(__name__).warning(
                "llm.costReport: skipped %s malformed ledger record(s)", skipped
            )
        lines = list(grouped.values())
        totals: CostReportResultTotals = {
            "calls": sum(line["calls"] for line in lines),
            "inputTokens": sum(line["inputTokens"] for line in lines),
            "outputTokens": sum(line["outputTokens"] for line in lines),
        }
        priced = [line["estimatedCostUsd"] for line in lines if "estimatedCostUsd" in line]
        if priced:
            totals["estimatedCostUsd"] = sum(priced)
        if input.get("close"):
            await port.delete([key])
        return {"lines": lines, "totals": totals}


@app.task(name="llm.costReport", retry=LLM_RETRY)
async def cost_report(ctx: TaskContext, input: CostReportInput) -> CostReportResult:
    return await cost_report_impl(ctx, input)
