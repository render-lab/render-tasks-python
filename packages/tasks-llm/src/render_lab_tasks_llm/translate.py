from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .retry import LLM_RETRY
from .types import TranslateInput, TranslateResult


async def translate_impl(
    ctx: TaskContext, input: TranslateInput, *, deps: LlmDeps | None = None
) -> TranslateResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.translate", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        source = f"from {input['sourceLang']} " if input.get("sourceLang") else ""
        prompt = (
            f"Translate the following text {source}into {input['targetLang']}:\n"
            f'"""\n{input["text"]}\n"""'
        )
        response = await deps.chat(
            {
                "model": model,
                "system": (
                    "You are a professional translator. Translate the text faithfully, preserving "
                    "meaning, tone, and formatting. Output only the translation, with no "
                    "preamble, notes, or quotation marks."
                ),
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": max(512, len(input["text"].encode("utf-16-le")) // 2),
            }
        )
        result: TranslateResult = {
            "text": response["text"].strip(),
            "targetLang": input["targetLang"],
            "model": response["model"],
        }
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.translate", retry=LLM_RETRY)
async def translate(ctx: TaskContext, input: TranslateInput) -> TranslateResult:
    return await translate_impl(ctx, input)
