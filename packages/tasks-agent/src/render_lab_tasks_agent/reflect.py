from render import TaskContext
from render_lab_tasks_llm.chat import resolve_model
from render_lab_tasks_llm.json import extract_json
from render_lab_tasks_llm.types import CompleteInput

from . import types as t
from ._app import app
from .client import CompletionDeps, completion_deps
from .prompts import build_reflect_prompt
from .retry import AGENT_RETRY


async def reflect_impl(
    ctx: TaskContext, input: t.ReflectInput, *, deps: CompletionDeps | None = None
) -> t.ReflectResult:
    resolved = completion_deps(ctx, deps)
    system, prompt = build_reflect_prompt(input)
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
    return {
        "done": parsed.get("done") is True,
        "critique": parsed["critique"] if isinstance(parsed.get("critique"), str) else "",
        "model": response["model"],
    }


@app.task(name="agent.reflect", retry=AGENT_RETRY)
async def reflect(ctx: TaskContext, input: t.ReflectInput) -> t.ReflectResult:
    return await reflect_impl(ctx, input)
