"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from render_lab_tasks_core.http import nullish

from . import types as t

UNLOCK_SCRIPT = (
    "if redis.call('get', KEYS[1]) == ARGV[1] then "
    "return redis.call('del', KEYS[1]) else return 0 end"
)


class CommandPort(Protocol):
    async def execute_command(self, *args: Any) -> Any: ...


class Port(Protocol):
    async def delete(self, input: t.DeleteInput) -> t.DeleteResult: ...
    async def expire(self, input: t.ExpireInput) -> t.ExpireResult: ...
    async def get(self, input: t.GetInput) -> t.GetResult: ...
    async def incr(self, input: t.IncrInput) -> t.IncrResult: ...
    async def list_push(self, input: t.ListPushInput) -> t.ListPushResult: ...
    async def list_range(self, input: t.ListRangeInput) -> t.ListRangeResult: ...
    async def lock(self, input: t.LockInput) -> t.LockResult: ...
    async def unlock(self, input: t.UnlockInput) -> t.UnlockResult: ...
    async def set(self, input: t.SetInput) -> t.SetResult: ...


@dataclass(frozen=True)
class Deps:
    render_kv: Port


def redis_number(value: float) -> int | float:
    """JS numbers stringify integral floats without a decimal suffix."""
    return int(value) if isinstance(value, float) and value.is_integer() else value


class Client:
    def __init__(self, redis: CommandPort) -> None:
        self.redis = redis

    async def get(self, input: t.GetInput) -> t.GetResult:
        return {"value": await self.redis.execute_command("GET", input["key"])}

    async def set(self, input: t.SetInput) -> t.SetResult:
        args: list[Any] = ["SET", input["key"], input["value"]]
        if input.get("ttlSeconds") is not None:
            args.extend(["EX", redis_number(input["ttlSeconds"])])
        await self.redis.execute_command(*args)
        return {"ok": True}

    async def incr(self, input: t.IncrInput) -> t.IncrResult:
        return {
            "value": await self.redis.execute_command(
                "INCRBY", input["key"], redis_number(nullish(input.get("by"), 1))
            )
        }

    async def expire(self, input: t.ExpireInput) -> t.ExpireResult:
        return {
            "applied": await self.redis.execute_command(
                "EXPIRE", input["key"], redis_number(input["ttlSeconds"])
            )
            == 1
        }

    async def delete(self, input: t.DeleteInput) -> t.DeleteResult:
        return {
            "deleted": await self.redis.execute_command("DEL", *input["keys"])
            if input["keys"]
            else 0
        }

    async def lock(self, input: t.LockInput) -> t.LockResult:
        result = await self.redis.execute_command(
            "SET", input["key"], input["token"], "EX", redis_number(input["ttlSeconds"]), "NX"
        )
        # redis-py maps OK to True, while ioredis returns the string.
        return {"acquired": result is True or result == "OK"}

    async def unlock(self, input: t.UnlockInput) -> t.UnlockResult:
        result = await self.redis.execute_command(
            "EVAL", UNLOCK_SCRIPT, 1, input["key"], input["token"]
        )
        return {"released": result == 1}

    async def list_push(self, input: t.ListPushInput) -> t.ListPushResult:
        if not input["values"]:
            raise ValueError("kv.listPush requires at least one value")
        length = await self.redis.execute_command("RPUSH", input["key"], *input["values"])
        if input.get("ttlSeconds") is not None:
            await self.redis.execute_command(
                "EXPIRE", input["key"], redis_number(input["ttlSeconds"])
            )
        return {"length": length}

    async def list_range(self, input: t.ListRangeInput) -> t.ListRangeResult:
        return {
            "values": await self.redis.execute_command(
                "LRANGE",
                input["key"],
                redis_number(nullish(input.get("start"), 0)),
                redis_number(nullish(input.get("stop"), -1)),
            )
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        url = os.environ.get("REDIS_URL")
        if not url:
            raise ValueError(
                "REDIS_URL is required for the render-kv tasks "
                "(kv.get, set, incr, expire, delete, lock, unlock). "
                "Render injects it for a linked Key Value instance, "
                "reachable over the private network."
            )
        async with Redis.from_url(
            url,
            decode_responses=True,
            retry=Retry(NoBackoff(), 0),
            retry_on_error=[],
            socket_connect_timeout=30,
            socket_timeout=30,
        ) as redis:
            yield Deps(render_kv=Client(redis))


RenderKvPort = Port
RenderKvClient = Client
RenderKvDeps = Deps
