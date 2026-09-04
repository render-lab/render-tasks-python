import json
from unittest.mock import AsyncMock

import pytest
from render_lab_tasks_llm.chat import DEFAULT_MODEL, LlmDeps
from render_lab_tasks_llm.tasks import classify_impl, summarize_impl


def deps_for(text, **extra):
    return LlmDeps(
        chat=AsyncMock(
            return_value={"text": text, "model": "resolved-model", "provider": "openai", **extra}
        )
    )


@pytest.mark.parametrize(
    "text,expected",
    [
        ('{"labels":["bug","bug","invented",4,"docs"],"reasoning":"why"}', ["bug", "docs"]),
        ('```json\n{"labels":["docs"]}\n```', ["docs"]),
        ('Here: {"labels":["bug"]} done.', ["bug"]),
        ("not json", []),
        ('{"labels":["bug"],"confidence":NaN}', []),
        ('{"labels":["bug"],"confidence":Infinity}', []),
        ("null", []),
        ("[]", []),
        ('{"labels":"bug"}', []),
    ],
)
async def test_classification_filtering_and_json(ctx, text, expected):
    result = await classify_impl(
        ctx, {"text": "x", "labels": [{"name": "bug"}, {"name": "docs"}]}, deps=deps_for(text)
    )
    assert result["labels"] == expected
    assert result["model"] == "resolved-model"
    assert "usage" not in result
    assert json.loads(json.dumps(result)) == result


async def test_deduplicates_before_cap_and_preserves_prompt(ctx):
    deps = deps_for('{"labels":["bug","bug","docs"],"reasoning":"Because"}')
    result = await classify_impl(
        ctx,
        {
            "text": "crash",
            "labels": [{"name": "bug", "description": "defect"}, {"name": "docs"}],
            "maxLabels": 2,
        },
        deps=deps,
    )
    assert result["labels"] == ["bug", "docs"]
    assert result["reasoning"] == "Because"
    request = deps.chat.await_args.args[0]
    assert request["maxTokens"] == 512
    assert "- bug: defect\n- docs" in request["messages"][0]["content"]


@pytest.mark.parametrize("model", [None, "openai/override"])
async def test_model_precedence_and_null_defaults(ctx, monkeypatch, model):
    monkeypatch.setenv("LLM_MODEL", "openai/from-env")
    deps = deps_for('{"labels":[]}')
    await classify_impl(
        ctx, {"text": "x", "labels": [], "model": model, "maxLabels": None}, deps=deps
    )
    request = deps.chat.await_args.args[0]
    assert request["model"] == (model or "openai/from-env")
    assert "Choose up to 3 labels" in request["messages"][0]["content"]


async def test_summary_instructions_budget_trim_and_default_model(ctx):
    deps = deps_for("  Summary. \n")
    result = await summarize_impl(
        ctx, {"text": "body", "instructions": "Focus on risks", "maxWords": 30}, deps=deps
    )
    assert result == {"summary": "Summary.", "model": "resolved-model"}
    request = deps.chat.await_args.args[0]
    assert request["model"] == DEFAULT_MODEL
    assert request["maxTokens"] == 256
    assert request["messages"][0]["content"].startswith("Focus on risks\n\n")
    assert "30 words" in request["messages"][0]["content"]


async def test_summary_null_default_and_large_word_budget(ctx):
    deps = deps_for("Summary")
    await summarize_impl(ctx, {"text": "x", "maxWords": None}, deps=deps)
    assert deps.chat.await_args.args[0]["maxTokens"] == 480
    await summarize_impl(ctx, {"text": "x", "maxWords": 300}, deps=deps)
    assert deps.chat.await_args.args[0]["maxTokens"] == 1200


@pytest.mark.parametrize("value", [-1, True, 2.5])
async def test_invalid_counts_fail_before_spend(ctx, value):
    deps = deps_for("unused")
    with pytest.raises(ValueError):
        await classify_impl(ctx, {"text": "x", "labels": [], "maxLabels": value}, deps=deps)
    with pytest.raises(ValueError):
        await summarize_impl(ctx, {"text": "x", "maxWords": value}, deps=deps)
    deps.chat.assert_not_awaited()


async def test_zero_label_cap(ctx):
    result = await classify_impl(
        ctx,
        {"text": "x", "labels": [{"name": "bug"}], "maxLabels": 0},
        deps=deps_for('{"labels":["bug"]}'),
    )
    assert result["labels"] == []


async def test_usage_and_ledger(ctx):
    chat = deps_for("Summary", usage={"inputTokens": 100, "outputTokens": 20}).chat
    ledger = AsyncMock()
    result = await summarize_impl(
        ctx,
        {"text": "x", "model": "openai/gpt-4o-mini", "ledger": "L1"},
        deps=LlmDeps(chat=chat, cost_ledger=ledger),
    )
    assert result["usage"] == {"inputTokens": 100, "outputTokens": 20, "estimatedCostUsd": 0.000027}
    key, values, ttl = ledger.list_push.await_args.args
    assert key == "llm:cost:L1"
    assert ttl == 172800
    record = json.loads(values[0])
    assert record["task"] == "llm.summarize"
    assert record["model"] == "openai/gpt-4o-mini"
    assert record["at"].endswith("Z")


@pytest.mark.parametrize(
    "env", [{}, {"LLM_PRICING": "bad"}, {"LLM_COST_LEDGER_TTL_SECONDS": "nan"}]
)
async def test_bad_ledger_config_fails_before_spend(ctx, monkeypatch, env):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    deps = deps_for("unused")
    with pytest.raises(ValueError):
        await summarize_impl(ctx, {"text": "x", "ledger": "L1"}, deps=deps)
    deps.chat.assert_not_awaited()


async def test_observability_failure_does_not_fail_completed_call(ctx, monkeypatch, caplog):
    deps = deps_for("Summary", usage={"inputTokens": 10})
    monkeypatch.setenv("LLM_PRICING", "bad")
    result = await summarize_impl(ctx, {"text": "x"}, deps=deps)
    assert result["summary"] == "Summary"
    assert result["usage"] == {"inputTokens": 10}
    monkeypatch.delenv("LLM_PRICING")
    ledger = AsyncMock()
    ledger.list_push.side_effect = RuntimeError("test store unavailable")
    result = await summarize_impl(
        ctx, {"text": "x", "ledger": "L1"}, deps=LlmDeps(chat=deps.chat, cost_ledger=ledger)
    )
    assert result["summary"] == "Summary"
    assert "append failed" in caplog.text


async def test_unknown_price_omitted_and_override_supported(ctx, monkeypatch):
    deps = deps_for("Summary", usage={"inputTokens": 100})
    result = await summarize_impl(ctx, {"text": "x", "model": "openai/custom"}, deps=deps)
    assert "estimatedCostUsd" not in result["usage"]
    monkeypatch.setenv("LLM_PRICING", '{"openai/custom":{"inputUsdPerMTok":2}}')
    result = await summarize_impl(ctx, {"text": "x", "model": "openai/custom"}, deps=deps)
    assert result["usage"]["estimatedCostUsd"] == 0.0002


async def test_default_redis_adapter_and_cleanup_failure(ctx, monkeypatch, caplog):
    from unittest.mock import Mock

    from redis.asyncio import Redis

    client = AsyncMock()
    client.rpush.return_value = 1
    client.aclose.side_effect = RuntimeError("fixture cleanup failure")
    factory = Mock(return_value=client)
    monkeypatch.setattr(Redis, "from_url", factory)
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("LLM_COST_LEDGER_TTL_SECONDS", "90.9")
    result = await classify_impl(
        ctx, {"text": "x", "labels": [], "ledger": "test"}, deps=deps_for('{"labels":[]}')
    )
    assert result["labels"] == []
    assert factory.call_args.kwargs["retry"].get_retries() == 0
    assert client.rpush.await_args.args[0] == "llm:cost:test"
    client.expire.assert_awaited_once_with("llm:cost:test", 90)
    client.aclose.assert_awaited_once()
    assert "cleanup failed" in caplog.text


async def test_subsecond_ledger_ttl_fails_before_spend(ctx, monkeypatch):
    monkeypatch.setenv("LLM_COST_LEDGER_TTL_SECONDS", "0.5")
    deps = LlmDeps(chat=AsyncMock(), cost_ledger=AsyncMock())
    with pytest.raises(ValueError, match="at least one second"):
        await summarize_impl(ctx, {"text": "x", "ledger": "L1"}, deps=deps)
    deps.chat.assert_not_awaited()
    deps.cost_ledger.list_push.assert_not_awaited()
