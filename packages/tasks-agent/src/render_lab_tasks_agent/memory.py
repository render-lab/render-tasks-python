from dataclasses import dataclass
from typing import Protocol

from render import TaskContext

from ._app import app
from .retry import AGENT_RETRY
from .types import MemoryInput, MemoryResult


class MemoryKvPort(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def set(self, key: str, value: str) -> None: ...


@dataclass(frozen=True)
class MemoryDeps:
    kv: MemoryKvPort | None = None


async def memory_impl(
    ctx: TaskContext, input: MemoryInput, *, deps: MemoryDeps | None = None
) -> MemoryResult:
    if deps is None or deps.kv is None:
        raise ValueError(
            "agent.memory: no KV store configured — inject deps.kv (e.g. from "
            "@render-lab/tasks-render-kv) with { get(key), set(key, value) }."
        )
    if input["op"] == "get":
        return {"key": input["key"], "value": await deps.kv.get(input["key"])}
    if input["op"] == "set":
        if "value" not in input:
            raise ValueError(f'agent.memory: "set" requires a value for key "{input["key"]}".')
        await deps.kv.set(input["key"], input["value"])
        return {"key": input["key"], "ok": True}
    raise ValueError(f'agent.memory: unknown op "{input["op"]}" (expected "get" or "set").')


@app.task(name="agent.memory", retry=AGENT_RETRY)
async def memory(ctx: TaskContext, input: MemoryInput) -> MemoryResult:
    return await memory_impl(ctx, input)
