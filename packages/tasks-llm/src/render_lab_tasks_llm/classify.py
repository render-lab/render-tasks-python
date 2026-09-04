from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .json import count_or_default, extract_json
from .retry import LLM_RETRY
from .types import ClassifyInput, ClassifyResult


async def classify_impl(
    ctx: TaskContext,
    input: ClassifyInput,
    *,
    deps: LlmDeps | None = None,
) -> ClassifyResult:
    deps = LlmDeps() if deps is None else deps
    model = resolve_model(input.get("model"))
    maximum = count_or_default(input.get("maxLabels"), 3, "maxLabels")
    allowed = {label["name"] for label in input["labels"]}
    label_list = "\n".join(
        f"- {label['name']}" + (f": {label['description']}" if label.get("description") else "")
        for label in input["labels"]
    )
    prompt = (
        f'Text to classify:\n"""\n{input["text"]}\n"""\n\n'
        f"Available labels:\n{label_list}\n\n"
        f"Choose up to {maximum} labels that apply. Respond as JSON: "
        '{"labels": string[], "reasoning": string}. Use only label names from the '
        "list above. If none apply, return an empty array."
    )
    async with record_usage(
        "llm.classify", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        response = await deps.chat(
            {
                "model": model,
                "system": "You are a precise text classifier. Choose the labels that best "
                "apply from the provided set, using only names from that set. "
                "Respond with a single JSON object and nothing else.",
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": 512,
            }
        )
        parsed = extract_json(response["text"])
        parsed = parsed if isinstance(parsed, dict) else {}
        raw = parsed.get("labels")
        raw = raw if isinstance(raw, list) else []
        labels = list(
            dict.fromkeys(label for label in raw if isinstance(label, str) and label in allowed)
        )[:maximum]
        result: ClassifyResult = {"labels": labels, "model": response["model"]}
        if isinstance(parsed.get("reasoning"), str):
            result["reasoning"] = parsed["reasoning"]
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.classify", retry=LLM_RETRY)
async def classify(ctx: TaskContext, input: ClassifyInput) -> ClassifyResult:
    return await classify_impl(ctx, input)
