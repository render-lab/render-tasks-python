from render import TaskContext
from render_lab_tasks_llm.chat import resolve_model
from render_lab_tasks_llm.types import CompleteInput

from . import types as t
from ._app import app
from .client import CompletionDeps, completion_deps
from .prompts import build_compress_prompt
from .retry import AGENT_RETRY


async def compress_history_impl(
    ctx: TaskContext, input: t.CompressHistoryInput, *, deps: CompletionDeps | None = None
) -> t.CompressHistoryResult:
    if not input["history"]:
        return {"summary": ""}
    resolved = completion_deps(ctx, deps)
    system, prompt = build_compress_prompt(input)
    request: CompleteInput = {
        "prompt": prompt,
        "system": system,
        "model": resolve_model(input.get("model")),
    }
    if "ledger" in input:
        request["ledger"] = input["ledger"]
    response = await resolved.complete(request)
    return {"summary": response["text"].strip()}


@app.task(name="agent.compressHistory", retry=AGENT_RETRY)
async def compress_history(
    ctx: TaskContext, input: t.CompressHistoryInput
) -> t.CompressHistoryResult:
    return await compress_history_impl(ctx, input)
