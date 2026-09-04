"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class MemoryResultValueVariant2(TypedDict):
    key: str
    ok: Literal[True]


class MemoryResultValueVariant1(TypedDict):
    key: str
    value: str | None


type Json = str | float | bool | None | list[Json] | dict[str, Json]


class AgentTool(TypedDict):
    name: str
    description: str
    parameters: dict[str, Json]


class AgentStepRecord(TypedDict):
    thought: NotRequired[str]
    tool: NotRequired[str]
    args: NotRequired[dict[str, Json]]
    observation: NotRequired[str]


class AgentAction(TypedDict):
    type: Literal["tool"] | Literal["final"]
    thought: NotRequired[str]
    tool: NotRequired[str]
    args: NotRequired[dict[str, Json]]
    answer: NotRequired[str]


class PlanInput(TypedDict):
    goal: str
    context: NotRequired[str]
    model: NotRequired[str]
    ledger: NotRequired[str]


class PlanResult(TypedDict):
    steps: list[str]
    model: str


class StepInput(TypedDict):
    goal: str
    history: list[AgentStepRecord]
    tools: list[AgentTool]
    system: NotRequired[str]
    model: NotRequired[str]
    ledger: NotRequired[str]


class StepResult(AgentAction):
    model: str


class ReflectInput(TypedDict):
    goal: str
    history: list[AgentStepRecord]
    model: NotRequired[str]
    ledger: NotRequired[str]


class ReflectResult(TypedDict):
    done: bool
    critique: str
    model: str


class LoopInput(TypedDict):
    goal: str
    toolNames: NotRequired[list[str]]
    maxSteps: NotRequired[float]
    system: NotRequired[str]
    model: NotRequired[str]
    ledger: NotRequired[str]


class LoopResult(TypedDict):
    answer: str
    steps: list[AgentStepRecord]
    stepCount: float
    stoppedReason: Literal["final"] | Literal["maxSteps"]


class RunToolInput(TypedDict):
    tool: str
    args: NotRequired[dict[str, Json]]


class RunToolResult(TypedDict):
    tool: str
    output: str


class CompressHistoryInput(TypedDict):
    history: list[AgentStepRecord]
    maxWords: NotRequired[float]
    model: NotRequired[str]
    ledger: NotRequired[str]


class CompressHistoryResult(TypedDict):
    summary: str


class AgentRoute(TypedDict):
    name: str
    description: str


class RouteInput(TypedDict):
    goal: str
    routes: list[AgentRoute]
    model: NotRequired[str]
    ledger: NotRequired[str]


class RouteResult(TypedDict):
    route: str
    reasoning: NotRequired[str]


class MemoryInput(TypedDict):
    op: Literal["get"] | Literal["set"]
    key: str
    value: NotRequired[str]


type MemoryResult = MemoryResultValueVariant1 | MemoryResultValueVariant2
