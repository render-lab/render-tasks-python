from render import TaskContext
from render_lab_tasks_core.http import js_string
from render_lab_tasks_llm.chat import resolve_model
from render_lab_tasks_llm.json import extract_json
from render_lab_tasks_llm.types import CompleteInput

from . import types as t
from ._app import app
from .client import CompletionDeps, completion_deps
from .prompts import build_plan_prompt
from .retry import AGENT_RETRY


async def plan_impl(
    ctx: TaskContext, input: t.PlanInput, *, deps: CompletionDeps | None = None
) -> t.PlanResult:
    resolved = completion_deps(ctx, deps)
    system, prompt = build_plan_prompt(input)
    request: CompleteInput = {
        "prompt": prompt,
        "system": system,
        "model": resolve_model(input.get("model")),
    }
    if "ledger" in input:
        request["ledger"] = input["ledger"]
    response = await resolved.complete(request)
    parsed = extract_json(response["text"])
    steps = parsed.get("steps") if isinstance(parsed, dict) else None
    return {
        "steps": [js_string(s) for s in steps] if isinstance(steps, list) else [],
        "model": response["model"],
    }


@app.task(name="agent.plan", retry=AGENT_RETRY)
async def plan(ctx: TaskContext, input: t.PlanInput) -> t.PlanResult:
    return await plan_impl(ctx, input)
