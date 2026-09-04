import os

from render import TaskContext

from ._app import app
from .cost_ledger import record_usage
from .embedding import DEFAULT_EMBED_MODEL, EmbedDeps
from .retry import LLM_RETRY
from .types import EmbedInput, EmbedResult


async def embed_impl(
    ctx: TaskContext, input: EmbedInput, *, deps: EmbedDeps | None = None
) -> EmbedResult:
    deps = deps or EmbedDeps()
    model = input.get("model", os.environ.get("LLM_EMBED_MODEL", DEFAULT_EMBED_MODEL))
    async with record_usage("llm.embed", model, input.get("ledger"), deps.cost_ledger) as recorder:
        if not input["texts"]:
            return {"embeddings": [], "model": model}
        response = await deps.embed({"model": model, "texts": input["texts"]})
        result: EmbedResult = {"embeddings": response["embeddings"], "model": response["model"]}
        usage = await recorder.finish(response.get("usage"))
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.embed", retry=LLM_RETRY)
async def embed(ctx: TaskContext, input: EmbedInput) -> EmbedResult:
    return await embed_impl(ctx, input)
