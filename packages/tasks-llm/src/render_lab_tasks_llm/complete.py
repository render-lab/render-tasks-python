from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .retry import LLM_RETRY
from .skill_core import compose_system_with_skills
from .types import ChatRequest, CompleteInput, CompleteResult


async def complete_impl(
    ctx: TaskContext, input: CompleteInput, *, deps: LlmDeps | None = None
) -> CompleteResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.complete", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        system = await compose_system_with_skills(
            ctx, input.get("skills"), input.get("system"), deps.skills
        )
        request: ChatRequest = {
            "model": model,
            "messages": [{"role": "user", "content": input["prompt"]}],
            "maxTokens": input.get("maxTokens", 1024),
        }
        if system is not None:
            request["system"] = system
        response = await deps.chat(request)
        result: CompleteResult = {"text": response["text"], "model": response["model"]}
        if "stopReason" in response:
            result["stopReason"] = response["stopReason"]
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.complete", retry=LLM_RETRY)
async def complete(ctx: TaskContext, input: CompleteInput) -> CompleteResult:
    return await complete_impl(ctx, input)
