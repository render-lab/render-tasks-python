from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .retry import LLM_RETRY
from .structured import structured
from .types import ExtractStrictInput, ExtractStrictResult


async def extract_strict_impl(
    ctx: TaskContext, input: ExtractStrictInput, *, deps: LlmDeps | None = None
) -> ExtractStrictResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.extractStrict", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        system = (
            "You extract structured fields from text. Use only what the text states; "
            "never invent a value. Call the provided tool exactly once."
        )
        if input.get("instructions"):
            system += "\n\n" + input["instructions"]
        response = await (deps.structured or structured)(
            {
                "model": model,
                "system": system,
                "messages": [{"role": "user", "content": input["text"]}],
                "maxTokens": input.get("maxTokens", 1024),
                "schema": input["schema"],
                "toolName": input.get("toolName", "emit"),
            }
        )
        result: ExtractStrictResult = {"data": response["data"], "model": response["model"]}
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.extractStrict", retry=LLM_RETRY)
async def extract_strict(ctx: TaskContext, input: ExtractStrictInput) -> ExtractStrictResult:
    return await extract_strict_impl(ctx, input)
