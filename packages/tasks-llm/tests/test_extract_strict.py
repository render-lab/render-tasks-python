from unittest.mock import AsyncMock

import pytest
from jsonschema.exceptions import SchemaError
from render_lab_tasks_llm.chat import LlmDeps
from render_lab_tasks_llm.extract_strict import extract_strict_impl

SCHEMA = {
    "type": "object",
    "properties": {"n": {"type": "integer"}},
    "required": ["n"],
    "additionalProperties": False,
}


@pytest.mark.parametrize("data", [{}, {"n": "7"}, {"n": 7, "extra": True}, [1]])
async def test_rejects_bad_tool_arguments(ctx, data):
    emit = AsyncMock(return_value={"data": data, "model": "test"})
    with pytest.raises(ValueError, match="object schema"):
        await extract_strict_impl(
            ctx, {"text": "test", "schema": SCHEMA}, deps=LlmDeps(structured=emit)
        )
    emit.assert_awaited_once()


async def test_rejects_overflow_in_untyped_fields(ctx):
    emit = AsyncMock(return_value={"data": {"extra": [{"n": float("inf")}]}, "model": "test"})
    with pytest.raises(ValueError, match="JSON"):
        await extract_strict_impl(
            ctx, {"text": "test", "schema": {"type": "object"}}, deps=LlmDeps(structured=emit)
        )


async def test_accepts_valid_tool_arguments(ctx):
    emit = AsyncMock(return_value={"data": {"n": 7}, "model": "test"})
    result = await extract_strict_impl(
        ctx, {"text": "test", "schema": SCHEMA}, deps=LlmDeps(structured=emit)
    )
    assert result["data"] == {"n": 7}


async def test_invalid_schema_before_provider_call(ctx):
    emit = AsyncMock()
    with pytest.raises(SchemaError):
        await extract_strict_impl(
            ctx, {"text": "test", "schema": {"type": "invalid"}}, deps=LlmDeps(structured=emit)
        )
    emit.assert_not_awaited()
