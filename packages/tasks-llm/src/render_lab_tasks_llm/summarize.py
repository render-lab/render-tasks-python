from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .json import count_or_default
from .retry import LLM_RETRY
from .types import SummarizeInput, SummarizeResult


async def summarize_impl(
    ctx: TaskContext,
    input: SummarizeInput,
    *,
    deps: LlmDeps | None = None,
) -> SummarizeResult:
    deps = LlmDeps() if deps is None else deps
    model = resolve_model(input.get("model"))
    maximum = count_or_default(input.get("maxWords"), 120, "maxWords")
    instructions = input.get("instructions")
    prompt = (f"{instructions}\n\n" if instructions else "") + (
        f'Summarize the following in about {maximum} words or fewer:\n"""\n{input["text"]}\n"""'
    )
    async with record_usage(
        "llm.summarize", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        response = await deps.chat(
            {
                "model": model,
                "system": "You are a concise technical summarizer. Write plain, factual prose "
                "with no preamble and no closing remarks.",
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": max(256, maximum * 4),
            }
        )
        result: SummarizeResult = {"summary": response["text"].strip(), "model": response["model"]}
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.summarize", retry=LLM_RETRY)
async def summarize(ctx: TaskContext, input: SummarizeInput) -> SummarizeResult:
    return await summarize_impl(ctx, input)
