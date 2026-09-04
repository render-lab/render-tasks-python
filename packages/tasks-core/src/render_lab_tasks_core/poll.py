"""Checks execute once; the caller's durable policy owns re-attempts."""

import math
from collections.abc import Awaitable, Callable
from typing import Literal, TypedDict


async def poll_until[T](check: Callable[[], Awaitable[T]], message: str) -> T:
    value = await check()
    if value is None or value is False:
        raise RuntimeError(message)
    return value


async def poll_gate[T](
    state: Callable[[], Awaitable[Literal["wait", "fail", "done"]]],
    on_done: Callable[[], Awaitable[T]],
    *,
    wait_message: str,
    fail_message: str,
) -> T:
    outcome = await state()
    if outcome == "wait":
        raise RuntimeError(wait_message)
    if outcome == "fail":
        raise RuntimeError(fail_message)
    return await on_done()


class AwaitRetry(TypedDict):
    max_retries: int
    wait_duration_ms: int
    backoff_scaling: float


def await_retry(*, every_ms: int, for_ms: int) -> AwaitRetry:
    """Build SDK Retry keyword arguments without importing the SDK registry."""
    if every_ms <= 0 or for_ms < 0:
        raise ValueError("every_ms must be positive and for_ms must be nonnegative")
    return {
        "max_retries": math.ceil(for_ms / every_ms),
        "wait_duration_ms": every_ms,
        "backoff_scaling": 1,
    }
