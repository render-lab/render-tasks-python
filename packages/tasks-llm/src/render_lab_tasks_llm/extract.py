import json

from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .json import extract_json
from .retry import LLM_RETRY
from .types import ExtractInput, ExtractResult


async def extract_impl(
    ctx: TaskContext, input: ExtractInput, *, deps: LlmDeps | None = None
) -> ExtractResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.extract", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        shape = json.dumps(input["schema"], indent=2, ensure_ascii=False)
        head = input.get("instructions")
        prompt = (
            (head + "\n\n" if head else "")
            + f'Source text:\n"""\n{input["text"]}\n"""\n\nExtract the fields '
            f"described by this shape and return JSON matching it (same keys). Use "
            f"null when a value isn't present.\n{shape}"
        )
        response = await deps.chat(
            {
                "model": model,
                "system": "You are a precise information extractor. Read the source "
                "text and return a single JSON object matching the requested shape, "
                "and nothing else. Do not add commentary, code fences, or fields "
                "outside the shape.",
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": input.get("maxTokens", 1024),
            }
        )
        usage = await recorder.finish(response.get("usage"))
        data = extract_json(response["text"])
        if not isinstance(data, dict | list):
            raise ValueError(
                f"llm.extract: model did not return parseable JSON. Response: "
                f"{response['text'][:200]}"
            )
        result: ExtractResult = {"data": data, "model": response["model"]}
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.extract", retry=LLM_RETRY)
async def extract(ctx: TaskContext, input: ExtractInput) -> ExtractResult:
    return await extract_impl(ctx, input)
