"""Registration-free contexts for unit and composition tests."""

from __future__ import annotations

import inspect
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from render import TaskContext
    from render.workflows.task import TaskDefinition


def _no_run_metadata() -> Any:
    """Run metadata for a context with no real run: every ID is absent.

    render 1.11 added ``TaskContext.metadata``; older 1.x releases have no such
    type, so fall back to an object with the same attributes.
    """
    try:
        from render.workflows.context import (  # type: ignore[attr-defined,unused-ignore]
            TaskRunMetadata,
        )
    except ImportError:  # render < 1.11
        return SimpleNamespace(task_run_id=None, root_task_run_id=None, parent_task_run_id=None)
    return TaskRunMetadata()


class LocalContext:
    """Execute raw task functions recursively, without durability or retries."""

    @property
    def metadata(self) -> Any:
        return _no_run_metadata()

    async def run[**P, R](self, task: TaskDefinition[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
        if not callable(getattr(task, "func", None)):
            raise TypeError(f"local_ctx: {getattr(task, 'name', task)} is not a task definition")
        result = task.func(self, *args, **kwargs)
        if inspect.isawaitable(result):
            return cast(R, await result)
        return result


class FakeContext:
    """Fail any unstubbed chained dispatch."""

    @property
    def metadata(self) -> Any:
        return _no_run_metadata()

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
