"""Checks execute once; the caller's durable policy owns re-attempts."""

from collections.abc import Awaitable, Callable
from typing import Literal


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
