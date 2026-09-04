"""Provider routing and an injectable text-completion interface."""

import os
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Literal

import httpx

from .cost_ledger import CostLedgerPort
from .skill_core import SkillDeps
from .types import (
    ChatRequest,
    ChatResult,
    LlmUsage,
    StopReason,
    StructuredRequest,
    StructuredResult,
)

DEFAULT_MODEL = "anthropic/claude-opus-4-8"


@dataclass(frozen=True)
class ResolvedProvider:
    provider: Literal["openai", "anthropic", "google"]
    model: str
    key_names: tuple[str, ...]
    base_url: str | None = None


def resolve_provider(model: str, env: Mapping[str, str] | None = None) -> ResolvedProvider:
    env = os.environ if env is None else env
    if not model:
        raise ValueError("Model identifier must not be empty")
    if base := env.get("LLM_BASE_URL"):
        return ResolvedProvider("openai", model, ("LLM_API_KEY", "OPENAI_API_KEY"), base)
    prefix, slash, rest = model.partition("/")
    if not slash:
        raise ValueError("Model is missing a provider prefix: use anthropic/, openai/, or google/.")
    if not rest:
        raise ValueError("Model identifier after the provider prefix must not be empty")
    if prefix == "anthropic":
        return ResolvedProvider("anthropic", rest, ("ANTHROPIC_API_KEY",))
    if prefix == "openai":
        return ResolvedProvider("openai", rest, ("LLM_API_KEY", "OPENAI_API_KEY"))
    if prefix in ("google", "gemini"):
        return ResolvedProvider(
            "google",
            rest,
            ("GEMINI_API_KEY", "GOOGLE_GENERATIVE_AI_API_KEY"),
            "https://generativelanguage.googleapis.com/v1beta/openai/",
        )
    raise ValueError(f"Unknown model provider {prefix!r}; use anthropic/, openai/, or google/.")


def resolve_model(model: str | None) -> str:
    return model if model is not None else os.environ.get("LLM_MODEL", DEFAULT_MODEL)


async def chat(
    request: ChatRequest,
    *,
    env: Mapping[str, str] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ChatResult:
    """One provider attempt. The adapter owns its HTTP client and transport."""
    env = os.environ if env is None else env
    resolved = resolve_provider(request["model"], env)
    key = next((env[name] for name in resolved.key_names if env.get(name)), None)
    if not key:
        raise ValueError(f"Missing provider credential: set {' or '.join(resolved.key_names)}")
    max_tokens = request.get("maxTokens", 1024)
    # SDK imports and construction are lazy, as are all environment reads.
    if resolved.provider == "anthropic":
        from anthropic import AsyncAnthropic, omit
        from anthropic.types import MessageParam

        messages: list[MessageParam] = [
            {"role": m["role"], "content": m["content"]} for m in request["messages"]
        ]
        async with AsyncAnthropic(
            api_key=key,
            max_retries=0,
            timeout=120,
            http_client=httpx.AsyncClient(transport=transport, timeout=120),
        ) as client:
            async with client.messages.stream(
                model=resolved.model,
                max_tokens=max_tokens,
                messages=messages,
                system=request.get("system") or omit,
            ) as stream:
                response = await stream.get_final_message()
            return {
                "text": "".join(block.text for block in response.content if block.type == "text"),
                "model": resolved.model,
                "provider": "anthropic",
                "stopReason": "length"
                if response.stop_reason == "max_tokens"
                else "refusal"
                if response.stop_reason == "refusal"
                else "end",
                "usage": {
                    "inputTokens": response.usage.input_tokens,
                    "outputTokens": response.usage.output_tokens,
                },
            }

    from openai import AsyncOpenAI
    from openai import omit as openai_omit
    from openai.types.chat import ChatCompletionMessageParam

    openai_messages: list[ChatCompletionMessageParam] = []
    if system := request.get("system"):
        openai_messages.append({"role": "system", "content": system})
    for message in request["messages"]:
        if message["role"] == "user":
            openai_messages.append({"role": "user", "content": message["content"]})
        else:
            openai_messages.append({"role": "assistant", "content": message["content"]})
    async with AsyncOpenAI(
        api_key=key,
        base_url=resolved.base_url or "https://api.openai.com/v1",
        max_retries=0,
        timeout=120,
        http_client=httpx.AsyncClient(transport=transport, timeout=120),
    ) as openai_client:
        stream_response = await openai_client.chat.completions.create(
            model=resolved.model,
            messages=openai_messages,
            max_tokens=max_tokens if resolved.base_url else openai_omit,
            max_completion_tokens=openai_omit if resolved.base_url else max_tokens,
            stream_options={"include_usage": True},
            stream=True,
        )
        # Consume raw chunks: the SDK's rich parsing helper throws on length or
        # filtering stops even without a response schema, unlike the TS adapter.
        parts: list[str] = []
        stop: StopReason = "end"
        usage: LlmUsage = {}
        async with stream_response:
            async for chunk in stream_response:
                if chunk.choices and chunk.choices[0].finish_reason:
                    reason = chunk.choices[0].finish_reason
                    stop = (
                        "length"
                        if reason == "length"
                        else "refusal"
                        if reason == "content_filter"
                        else "end"
                    )
                if chunk.choices and chunk.choices[0].delta.content:
                    parts.append(chunk.choices[0].delta.content)
                if chunk.usage is not None:
                    prompt = getattr(chunk.usage, "prompt_tokens", None)
                    output = getattr(chunk.usage, "completion_tokens", None)
                    total = getattr(chunk.usage, "total_tokens", None)
                    if prompt is not None:
                        usage["inputTokens"] = prompt
                    if total is not None and prompt is not None and total - prompt > (output or 0):
                        output = total - prompt
                    if output is not None:
                        usage["outputTokens"] = output
        return {
            "text": "".join(parts),
            "model": resolved.model,
            "provider": resolved.provider,
            "stopReason": stop,
            "usage": usage,
        }


@dataclass(frozen=True)
class LlmDeps:
    chat: Callable[[ChatRequest], Awaitable[ChatResult]] = chat
    cost_ledger: CostLedgerPort | None = None
    structured: Callable[[StructuredRequest], Awaitable[StructuredResult]] | None = None
    skills: SkillDeps | None = None
