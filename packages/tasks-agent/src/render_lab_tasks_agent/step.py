import json
from typing import cast

from render import TaskContext
from render_lab_tasks_llm.chat import resolve_model
from render_lab_tasks_llm.json import extract_json
from render_lab_tasks_llm.types import CompleteInput

from . import types as t
from ._app import app
from .client import CompletionDeps, completion_deps
from .prompts import build_step_prompt
from .retry import AGENT_RETRY


async def step_impl(
    ctx: TaskContext, input: t.StepInput, *, deps: CompletionDeps | None = None
) -> t.StepResult:
    resolved = completion_deps(ctx, deps)
    system, prompt = build_step_prompt(input)
    request: CompleteInput = {
        "prompt": prompt,
        "system": system,
        "model": resolve_model(input.get("model")),
    }
    if "ledger" in input:
        request["ledger"] = input["ledger"]
    response = await resolved.complete(request)
    action = extract_json(response["text"])
    if not isinstance(action, dict) or action.get("type") not in ("tool", "final"):
        raise ValueError(
            f"agent.step: could not parse a valid AgentAction from model output: "
            f"{response['text'][:200]}"
        )
    if action["type"] == "tool" and not action.get("tool"):
        raise ValueError(
            f"agent.step: model returned a tool action without a tool name: "
            f"{response['text'][:200]}"
        )
    json.dumps(action, allow_nan=False)
    return cast(t.StepResult, {**action, "model": response["model"]})


@app.task(name="agent.step", retry=AGENT_RETRY)
async def step(ctx: TaskContext, input: t.StepInput) -> t.StepResult:
    return await step_impl(ctx, input)
