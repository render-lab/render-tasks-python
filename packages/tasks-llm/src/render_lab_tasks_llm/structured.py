"""Forced tool output through the same provider routing as chat."""

import json
import os
from collections.abc import Mapping
from typing import Any

import httpx

from .chat import resolve_provider
from .types import StructuredRequest, StructuredResult


async def structured(
    request: StructuredRequest,
    *,
    env: Mapping[str, str] | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> StructuredResult:
    env = os.environ if env is None else env
    resolved = resolve_provider(request["model"], env)
    key = next((env[name] for name in resolved.key_names if env.get(name)), None)
    if not key:
        raise ValueError(f"Missing provider credential: set {' or '.join(resolved.key_names)}")
    name = request.get("toolName", "emit")
    description = request.get(
        "toolDescription", "Return the extracted fields. Call this tool exactly once."
    )
    kwargs: dict[str, Any] = {"model": resolved.model, "messages": request["messages"]}
    if resolved.provider == "anthropic":
        from anthropic import AsyncAnthropic

        kwargs.update(
            max_tokens=request.get("maxTokens", 1024),
            tools=[{"name": name, "description": description, "input_schema": request["schema"]}],
            tool_choice={"type": "tool", "name": name},
        )
        if request.get("system"):
            kwargs["system"] = request["system"]
        async with AsyncAnthropic(
            api_key=key,
            max_retries=0,
            timeout=120,
            http_client=httpx.AsyncClient(transport=transport, timeout=120),
        ) as client:
            async with client.messages.stream(**kwargs) as stream:
                response = await stream.get_final_message()
            block = next((b for b in response.content if b.type == "tool_use"), None)
            if block is None:
                raise ValueError(
                    f'llm: model returned no tool_use block for "{name}" (stop_reason: '
                    f"{response.stop_reason})."
                )
            json.dumps(block.input, allow_nan=False)
            if not isinstance(block.input, dict):
                raise ValueError("llm: tool input must be a JSON object")
            return {
                "data": block.input,
                "model": resolved.model,
                "provider": resolved.provider,
                "usage": {
                    "inputTokens": response.usage.input_tokens,
                    "outputTokens": response.usage.output_tokens,
                },
            }
    from openai import AsyncOpenAI

    kwargs["messages"] = (
        [{"role": "system", "content": request["system"]}] if request.get("system") else []
    ) + request["messages"]
    kwargs["max_tokens" if resolved.base_url else "max_completion_tokens"] = request.get(
        "maxTokens", 1024
    )
    kwargs.update(
        tools=[
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": request["schema"],
                },
            }
        ],
        tool_choice={"type": "function", "function": {"name": name}},
    )
    async with AsyncOpenAI(
        api_key=key,
        base_url=resolved.base_url or "https://api.openai.com/v1",
        max_retries=0,
        timeout=120,
        http_client=httpx.AsyncClient(transport=transport, timeout=120),
    ) as openai:
        reply: Any = await openai.chat.completions.create(**kwargs)
        choice = reply.choices[0] if reply.choices else None
        calls = choice.message.tool_calls if choice else None
        args = getattr(getattr(calls[0], "function", None), "arguments", None) if calls else None
        if not args:
            raise ValueError(
                f'llm: model returned no tool call for "{name}" (finish_reason: '
                f"{choice.finish_reason if choice else 'undefined'})."
            )
        data = json.loads(
            args,
            parse_constant=lambda value: (_ for _ in ()).throw(
                ValueError(f"Invalid JSON number: {value}")
            ),
        )
        json.dumps(data, allow_nan=False)
        if not isinstance(data, dict):
            raise ValueError("llm: tool input must be a JSON object")
        result: StructuredResult = {
            "data": data,
            "model": resolved.model,
            "provider": resolved.provider,
            "usage": {},
        }
        if reply.usage:
            prompt, output, total = (
                reply.usage.prompt_tokens,
                reply.usage.completion_tokens,
                reply.usage.total_tokens,
            )
            if prompt is not None:
                result["usage"]["inputTokens"] = prompt
            if total is not None and prompt is not None and total - prompt > (output or 0):
                output = total - prompt
            if output is not None:
                result["usage"]["outputTokens"] = output
        return result
