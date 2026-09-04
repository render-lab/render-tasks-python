from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .retry import LLM_RETRY
from .skill_core import compose_system_with_skills
from .types import ChatRequest, ChatTurnInput, ChatTurnResult


async def chat_turn_impl(
    ctx: TaskContext, input: ChatTurnInput, *, deps: LlmDeps | None = None
) -> ChatTurnResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage("llm.chat", model, input.get("ledger"), deps.cost_ledger) as recorder:
        system = await compose_system_with_skills(
            ctx, input.get("skills"), input.get("system"), deps.skills
        )
        request: ChatRequest = {
            "model": model,
            "messages": input["messages"],
            "maxTokens": input.get("maxTokens", 1024),
        }
        if system is not None:
            request["system"] = system
        response = await deps.chat(request)
        result: ChatTurnResult = {"text": response["text"], "model": response["model"]}
        if "stopReason" in response:
            result["stopReason"] = response["stopReason"]
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.chat", retry=LLM_RETRY)
async def chat_turn(ctx: TaskContext, input: ChatTurnInput) -> ChatTurnResult:
    return await chat_turn_impl(ctx, input)
