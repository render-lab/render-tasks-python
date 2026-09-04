"""Injected completions and a registry of durable tool bindings."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from render import TaskContext
from render_lab_tasks_llm.types import CompleteInput, CompleteResult

from .types import AgentTool, Json, StepInput, StepResult


@dataclass(frozen=True)
class ToolBinding:
    spec: AgentTool
    run: Callable[[TaskContext, dict[str, Json]], Awaitable[str]]


tool_registry: dict[str, ToolBinding] = {}


def register_agent_tool(binding: ToolBinding) -> None:
    tool_registry[binding.spec["name"]] = binding


@dataclass(frozen=True)
class CompletionDeps:
    complete: Callable[[CompleteInput], Awaitable[CompleteResult]]


def completion_deps(ctx: TaskContext, deps: CompletionDeps | None) -> CompletionDeps:
    if deps is not None:
        return deps
    from render_lab_tasks_llm.complete import complete_impl

    async def complete(input: CompleteInput) -> CompleteResult:
        return await complete_impl(ctx, input)

    return CompletionDeps(complete=complete)


@dataclass(frozen=True)
class AgentDeps:
    step: Callable[[StepInput], Awaitable[StepResult]]
    tools: dict[str, ToolBinding] = field(default_factory=lambda: tool_registry)


def agent_deps(ctx: TaskContext, deps: AgentDeps | None) -> AgentDeps:
    if deps is not None:
        return deps
    from .step import step

    async def decide(input: StepInput) -> StepResult:
        return await ctx.run(step, input)

    return AgentDeps(step=decide)


PlanDeps = CompletionDeps
StepDeps = CompletionDeps
ReflectDeps = CompletionDeps
RouteDeps = CompletionDeps
CompressHistoryDeps = CompletionDeps
