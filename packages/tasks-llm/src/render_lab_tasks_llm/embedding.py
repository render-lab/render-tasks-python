"""One-attempt embedding adapter and injectable dependency seam."""

import os
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

import httpx

from .chat import resolve_provider
from .cost_ledger import CostLedgerPort
from .types import EmbedRequest, EmbedResult

DEFAULT_EMBED_MODEL = "openai/text-embedding-3-small"


async def embed_texts(
    request: EmbedRequest,
    *,
    env: Mapping[str, str] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> EmbedResult:
    env = os.environ if env is None else env
    resolved = resolve_provider(request["model"], env)
    if resolved.provider == "anthropic":
        raise ValueError(
            f'Model "{request["model"]}" cannot embed: Anthropic has no embeddings '
            f'endpoint. Use an "openai/..." model or set LLM_BASE_URL to route through a gateway.'
        )
    key = next((env[name] for name in resolved.key_names if env.get(name)), None)
    if not key:
        raise ValueError(f"Missing provider credential: set {' or '.join(resolved.key_names)}")
    from openai import AsyncOpenAI

    async with AsyncOpenAI(
        api_key=key,
        base_url=resolved.base_url or "https://api.openai.com/v1",
        max_retries=0,
        timeout=120,
        http_client=httpx.AsyncClient(transport=transport, timeout=120),
    ) as client:
        response = await client.embeddings.create(model=resolved.model, input=request["texts"])
        return {
            "embeddings": [item.embedding for item in sorted(response.data, key=lambda d: d.index)],
            "model": resolved.model,
            "usage": (
                {"inputTokens": response.usage.prompt_tokens}
                if response.usage is not None and response.usage.prompt_tokens is not None
                else {}
            ),
        }


@dataclass(frozen=True)
class EmbedDeps:
    embed: Callable[[EmbedRequest], Awaitable[EmbedResult]] = embed_texts
    cost_ledger: CostLedgerPort | None = None
