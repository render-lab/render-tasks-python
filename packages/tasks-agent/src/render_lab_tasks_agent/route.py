from render import TaskContext
from render_lab_tasks_llm.chat import resolve_model
from render_lab_tasks_llm.json import extract_json
from render_lab_tasks_llm.types import CompleteInput

from . import types as t
from ._app import app
from .client import CompletionDeps, completion_deps
from .prompts import build_route_prompt
from .retry import AGENT_RETRY


async def route_impl(
    ctx: TaskContext, input: t.RouteInput, *, deps: CompletionDeps | None = None
) -> t.RouteResult:
    if not input["routes"]:
        raise ValueError("agent.route: no routes provided to choose from.")
    resolved = completion_deps(ctx, deps)
    system, prompt = build_route_prompt(input)
    request: CompleteInput = {
        "prompt": prompt,
        "system": system,
        "model": resolve_model(input.get("model")),
    }
    if "ledger" in input:
        request["ledger"] = input["ledger"]
    response = await resolved.complete(request)
    parsed = extract_json(response["text"])
    parsed = parsed if isinstance(parsed, dict) else {}
    chosen = parsed.get("route")
    reasoning = parsed.get("reasoning")
    reasoning = reasoning if isinstance(reasoning, str) else None
    if isinstance(chosen, str) and any(r["name"] == chosen for r in input["routes"]):
        result: t.RouteResult = {"route": chosen}
        if reasoning is not None:
            result["reasoning"] = reasoning
        return result
    return {
        "route": input["routes"][0]["name"],
        "reasoning": reasoning + " (fell back to first route)"
        if reasoning
        else "fell back to first route (model returned no valid route)",
    }


@app.task(name="agent.route", retry=AGENT_RETRY)
async def route(ctx: TaskContext, input: t.RouteInput) -> t.RouteResult:
    return await route_impl(ctx, input)
