"""Registration-free contexts for unit and composition tests."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from render import TaskContext
    from render.workflows.task import TaskDefinition


class LocalContext:
    """Execute raw task functions recursively, without durability or retries."""

    async def run[**P, R](self, task: TaskDefinition[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
        if not callable(getattr(task, "func", None)):
            raise TypeError(f"local_ctx: {getattr(task, 'name', task)} is not a task definition")
        result = task.func(self, *args, **kwargs)
        if inspect.isawaitable(result):
            return cast(R, await result)
        return result


class FakeContext:
    """Fail any unstubbed chained dispatch."""

    async def run[**P, R](self, task: TaskDefinition[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
        raise RuntimeError(
            f'unexpected ctx.run("{getattr(task, "name", "unknown")}") '
            "- stub it via fake_ctx(override)"
        )


def fake_ctx(override: TaskContext | None = None) -> TaskContext:
    """Return a failing context, or an explicit context stub implementing run."""
    return override if override is not None else FakeContext()


def local_ctx() -> TaskContext:
    """Return a context that runs chained task bodies in the current process."""
    return LocalContext()
