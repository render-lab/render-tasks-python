"""Registration-free trigger contracts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import NotRequired, Protocol, TypedDict

type Json = None | bool | int | float | str | list[Json] | dict[str, Json]


class StartedRun(TypedDict):
    runId: str


class RunOutcome(StartedRun):
    status: str
    results: NotRequired[Json]
    timedOut: bool


class WorkflowDispatcher(Protocol):
    async def start(self, task: str, args: list[Json]) -> StartedRun: ...
    async def run(self, task: str, args: list[Json], timeout_ms: float) -> RunOutcome: ...


class WebhookRequest(TypedDict):
    headers: dict[str, str]
    rawBody: str


class WebhookContext(TypedDict):
    headers: dict[str, str]
    body: Json


class WebhookDispatch(TypedDict):
    task: str
    args: list[Json]


class WebhookAdapter(Protocol):
    def verify(self, request: WebhookRequest) -> bool: ...
    def map(self, context: WebhookContext) -> WebhookDispatch | None: ...


@dataclass(frozen=True)
class Adapter:
    """A pair of pure signature and event mapping functions."""

    verify: Callable[[WebhookRequest], bool]
    map: Callable[[WebhookContext], WebhookDispatch | None]


class CronResult(StartedRun):
    status: str
    results: NotRequired[Json]
