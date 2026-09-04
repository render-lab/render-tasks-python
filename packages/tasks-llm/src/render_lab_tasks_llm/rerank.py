from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .json import extract_json
from .retry import LLM_RETRY
from .types import RankedDocument, RerankInput, RerankResult


async def rerank_impl(
    ctx: TaskContext, input: RerankInput, *, deps: LlmDeps | None = None
) -> RerankResult:
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage("llm.rerank", model, input.get("ledger"), deps.cost_ledger) as recorder:
        docs = "\n".join(f"[{i}] {doc}" for i, doc in enumerate(input["documents"]))
        prompt = (
            f'Query:\n"""\n{input["query"]}\n"""\n\nDocuments (referenced by their '
            f"index):\n{docs}\n\n"
            + "Rank the documents by relevance to the query, most relevant first. "
            'Respond as JSON: {"ranked": [{"index": number, "score": number}]}. '
            '"index" is the document\'s number above; "score" is a relevance score '
            "in [0, 1]. Include every document exactly once."
        )
        response = await deps.chat(
            {
                "model": model,
                "system": "You are a relevance ranker. Given a query and a numbered "
                "list of documents, rank the documents from most to least relevant "
                "to the query. Respond with a single JSON object and nothing else.",
                "messages": [{"role": "user", "content": prompt}],
                "maxTokens": 1024,
            }
        )
        parsed = extract_json(response["text"])
        raw = parsed.get("ranked") if isinstance(parsed, dict) else None
        ranked: list[RankedDocument] = []
        seen: set[int] = set()
        for entry in raw if isinstance(raw, list) else []:
            if not isinstance(entry, dict):
                continue
            index = entry.get("index")
            if (
                isinstance(index, bool)
                or not isinstance(index, int | float)
                or not 0 <= index < len(input["documents"])
                or int(index) != index
                or index in seen
            ):
                continue
            seen.add(int(index))
            score = entry.get("score")
            ranked.append(
                {
                    "index": int(index),
                    "score": min(1, max(0, score))
                    if isinstance(score, int | float) and not isinstance(score, bool)
                    else 0,
                }
            )
        result: RerankResult = {
            "ranked": ranked[: int(input.get("topN", len(input["documents"])))],
            "model": response["model"],
        }
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.rerank", retry=LLM_RETRY)
async def rerank(ctx: TaskContext, input: RerankInput) -> RerankResult:
    return await rerank_impl(ctx, input)
