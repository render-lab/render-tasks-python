import json

import httpx
import pytest
from render_lab_tasks_llm.chat import chat, resolve_provider


def openai_events(text="Hello", finish="stop", usage=True):
    base = {"id": "chatcmpl-fixture", "object": "chat.completion.chunk", "created": 1, "model": "m"}
    chunks = [
        {
            **base,
            "choices": [
                {"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}
            ],
        },
        {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": finish}]},
    ]
    if usage is not False:
        chunks.append(
            {
                **base,
                "choices": [],
                "usage": usage
                if isinstance(usage, dict)
                else {"prompt_tokens": 15, "completion_tokens": 54, "total_tokens": 377},
            }
        )
    return "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"


@pytest.mark.parametrize(
    "model,env,host,wire_model,token_field,provider",
    [
        (
            "openai/test-model",
            {"OPENAI_API_KEY": "test-openai"},
            "api.openai.com",
            "test-model",
            "max_completion_tokens",
            "openai",
        ),
        (
            "anthropic/test-model",
            {"LLM_BASE_URL": "https://gateway.test/v1", "LLM_API_KEY": "test-gateway"},
            "gateway.test",
            "anthropic/test-model",
            "max_tokens",
            "openai",
        ),
        (
            "google/test-model",
            {"GEMINI_API_KEY": "test-google"},
            "generativelanguage.googleapis.com",
            "test-model",
            "max_tokens",
            "google",
        ),
        (
            "gemini/test-model",
            {"GOOGLE_GENERATIVE_AI_API_KEY": "test-google"},
            "generativelanguage.googleapis.com",
            "test-model",
            "max_tokens",
            "google",
        ),
    ],
)
async def test_routing_request_and_usage(model, env, host, wire_model, token_field, provider):
    requests = []

    def handler(request):
        requests.append(request)
        assert request.url.host == host
        body = json.loads(request.content)
        assert body["model"] == wire_model
        assert body[token_field] == 512
        assert len({"max_tokens", "max_completion_tokens"} & body.keys()) == 1
        assert body["stream_options"] == {"include_usage": True}
        assert body["stream"] is True
        assert body["messages"][0] == {"role": "system", "content": "System"}
        return httpx.Response(
            200, text=openai_events(), headers={"Content-Type": "text/event-stream"}
        )

    result = await chat(
        {
            "model": model,
            "system": "System",
            "maxTokens": 512,
            "messages": [{"role": "user", "content": "Hello"}],
        },
        env=env,
        transport=httpx.MockTransport(handler),
    )
    assert result == {
        "text": "Hello",
        "model": wire_model,
        "provider": provider,
        "stopReason": "end",
        "usage": {"inputTokens": 15, "outputTokens": 362},
    }
    assert len(requests) == 1


@pytest.mark.parametrize("finish", ["length", "content_filter"])
async def test_partial_text_and_absent_usage_preserve_ts_behavior(finish):
    result = await chat(
        {"model": "openai/test", "messages": []},
        env={"OPENAI_API_KEY": "test-key"},
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                text=openai_events("partial", finish, usage=False),
                headers={"Content-Type": "text/event-stream"},
            )
        ),
    )
    assert result["text"] == "partial"
    assert result["usage"] == {}


@pytest.mark.parametrize(
    "usage,expected",
    [
        ({"prompt_tokens": 15}, {"inputTokens": 15}),
        ({"completion_tokens": 5}, {"outputTokens": 5}),
        ({"prompt_tokens": 15, "total_tokens": 20}, {"inputTokens": 15, "outputTokens": 5}),
        ({}, {}),
    ],
)
async def test_partial_gateway_usage(usage, expected):
    result = await chat(
        {"model": "openai/test", "messages": []},
        env={"OPENAI_API_KEY": "test-key"},
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                text=openai_events(usage=usage),
                headers={"Content-Type": "text/event-stream"},
            )
        ),
    )
    assert result["usage"] == expected


def anthropic_events():
    events = [
        {
            "type": "message_start",
            "message": {
                "id": "msg-fixture",
                "type": "message",
                "role": "assistant",
                "content": [],
                "model": "test",
                "stop_reason": None,
                "stop_sequence": None,
                "usage": {"input_tokens": 3, "output_tokens": 0},
            },
        },
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": "Hello"},
        },
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": "end_turn", "stop_sequence": None},
            "usage": {"output_tokens": 2},
        },
        {"type": "message_stop"},
    ]
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events)


async def test_anthropic_stream_and_key_selection():
    def handler(request):
        assert request.headers["x-api-key"] == "test-anthropic"
        assert request.url.host == "api.anthropic.com"
        body = json.loads(request.content)
        assert body["max_tokens"] == 1024
        assert body["model"] == "test"
        return httpx.Response(
            200, text=anthropic_events(), headers={"Content-Type": "text/event-stream"}
        )

    result = await chat(
        {"model": "anthropic/test", "messages": [{"role": "user", "content": "Hi"}]},
        env={"ANTHROPIC_API_KEY": "test-anthropic"},
        transport=httpx.MockTransport(handler),
    )
    assert result == {
        "text": "Hello",
        "model": "test",
        "provider": "anthropic",
        "stopReason": "end",
        "usage": {"inputTokens": 3, "outputTokens": 2},
    }


@pytest.mark.parametrize("model", ["openai/test", "anthropic/test"])
@pytest.mark.parametrize("status", [429, 500])
async def test_sdk_does_not_retry(model, status):
    attempts = []

    def handler(request):
        attempts.append(request)
        return httpx.Response(
            status, json={"error": {"type": "rate_limit_error", "message": "fixture"}}
        )

    with pytest.raises(Exception) as error:
        await chat(
            {"model": model, "messages": []},
            env={"OPENAI_API_KEY": "test-key", "ANTHROPIC_API_KEY": "test-key"},
            transport=httpx.MockTransport(handler),
        )
    assert error.value.status_code == status
    assert len(attempts) == 1


async def test_google_never_falls_back_to_openai_credentials():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        await chat({"model": "google/test", "messages": []}, env={"OPENAI_API_KEY": "test-key"})


@pytest.mark.parametrize("model", ["missing-prefix", "unknown/test", "openai/"])
def test_invalid_model(model):
    with pytest.raises(ValueError):
        resolve_provider(model, {})


def test_gateway_rejects_empty_model():
    with pytest.raises(ValueError, match="empty"):
        resolve_provider("", {"LLM_BASE_URL": "https://gateway.test/v1"})
