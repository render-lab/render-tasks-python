"""Optional cost records; observability failures must not rebill a provider call."""

import json
import logging
import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from .pricing import estimate_cost, get_pricing
from .types import LlmUsage

logger = logging.getLogger(__name__)


class CostLedgerPort(Protocol):
    async def list_push(self, key: str, values: list[str], ttl_seconds: int) -> int: ...


@dataclass
class UsageRecorder:
    task: str
    model: str
    ledger: str | None
    port: CostLedgerPort | None
    env: Mapping[str, str]
    ttl: int

    async def finish(self, raw: LlmUsage | None) -> LlmUsage | None:
        usage = None if raw is None else raw.copy()
        if usage is not None:
            try:
                cost = estimate_cost(self.model, usage, self.env)
                if cost is not None:
                    usage["estimatedCostUsd"] = cost
            except Exception:
                logger.warning("LLM pricing lookup failed; returning usage without a cost estimate")
        if self.ledger and self.port is not None:
            try:
                record = {
                    "task": self.task,
                    "model": self.model,
                    **(usage or {}),
                    "at": datetime.now(UTC)
                    .isoformat(timespec="milliseconds")
                    .replace("+00:00", "Z"),
                }
                await self.port.list_push(f"llm:cost:{self.ledger}", [json.dumps(record)], self.ttl)
            except Exception:
                logger.warning(
                    "LLM cost ledger append failed; preserving the completed provider result"
                )
        return usage


@asynccontextmanager
async def record_usage(
    task: str,
    model: str,
    ledger: str | None,
    port: CostLedgerPort | None,
) -> AsyncIterator[UsageRecorder]:
    env = dict(os.environ)
    ttl = 172800
    if ledger:
        get_pricing(env)
        try:
            seconds = float(env.get("LLM_COST_LEDGER_TTL_SECONDS") or ttl)
            if not math.isfinite(seconds) or seconds < 1:
                raise ValueError
            ttl = math.floor(seconds)
        except ValueError:
            raise ValueError(
                "LLM_COST_LEDGER_TTL_SECONDS must be finite and at least one second"
            ) from None
    if not ledger or port is not None:
        yield UsageRecorder(task, model, ledger, port, env, ttl)
        return
    url = env.get("REDIS_URL")
    if not url:
        raise ValueError(
            "REDIS_URL is required when a ledger is passed, or inject a cost-ledger port"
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

    class RedisLedger:
        async def list_push(self, key: str, values: list[str], ttl_seconds: int) -> int:
            length = await client.rpush(key, *values)
            await client.expire(key, ttl_seconds)
            return int(length)

    try:
        yield UsageRecorder(task, model, ledger, RedisLedger(), env, ttl)
    finally:
        try:
            await client.aclose()
        except Exception:
            logger.warning("LLM cost ledger cleanup failed")
