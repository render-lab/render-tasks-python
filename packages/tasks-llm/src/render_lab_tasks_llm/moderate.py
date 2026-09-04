from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .json import extract_json
from .retry import LLM_RETRY
from .types import ModerateInput, ModerateResult

DEFAULT_MODERATION_CATEGORIES = ["hate", "harassment", "violence", "self-harm", "sexual", "spam"]


async def moderate_impl(
    ctx: TaskContext, input: ModerateInput, *, deps: LlmDeps | None = None
) -> ModerateResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.moderate", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        categories = input.get("categories") or DEFAULT_MODERATION_CATEGORIES
        lines = "\n".join("- " + c for c in categories)
        prompt = (
            f'Text to review:\n"""\n{input["text"]}\n"""\n\nPolicy categories:\n{lines}\n\n'
            + 'Respond as JSON: {"categories": string[], "reasoning": string}. '
            "List only the categories above that the text violates; use an empty "
            "array if none apply."
        )
        response = await deps.chat(
            {
                "model": model,
                "system": "You are a content-safety classifier. Decide which of "
                "the provided policy categories the text violates, using only "
                "names from that set. Respond with a single JSON object and nothing else.",
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": 512,
            }
        )
        parsed = extract_json(response["text"])
        parsed = parsed if isinstance(parsed, dict) else {}
        raw = parsed.get("categories")
        raw = raw if isinstance(raw, list) else []
        matched = list(dict.fromkeys(c for c in raw if isinstance(c, str) and c in categories))
        result: ModerateResult = {
            "flagged": bool(matched),
            "categories": matched,
            "model": response["model"],
        }
        if isinstance(parsed.get("reasoning"), str):
            result["reasoning"] = parsed["reasoning"]
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.moderate", retry=LLM_RETRY)
async def moderate(ctx: TaskContext, input: ModerateInput) -> ModerateResult:
    return await moderate_impl(ctx, input)
