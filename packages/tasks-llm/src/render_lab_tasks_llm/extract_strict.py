import json

from jsonschema import Draft7Validator
from referencing import Registry
from render import TaskContext

from ._app import app
from .chat import LlmDeps, resolve_model
from .cost_ledger import record_usage
from .retry import LLM_RETRY
from .structured import structured
from .types import ExtractStrictInput, ExtractStrictResult


async def extract_strict_impl(
    ctx: TaskContext, input: ExtractStrictInput, *, deps: LlmDeps | None = None
) -> ExtractStrictResult:
    schema = input["schema"]
    if schema.get("$async") or schema.get(
        "$schema", "http://json-schema.org/draft-07/schema"
    ) not in (
        "http://json-schema.org/draft-07/schema",
        "http://json-schema.org/draft-07/schema#",
    ):
        raise ValueError("llm.extractStrict requires a synchronous Draft 7 schema")
    Draft7Validator.check_schema(schema)
    # Use an offline registry so schemas cannot initiate remote reads.
    validator = Draft7Validator(schema, registry=Registry())
    deps = deps or LlmDeps()
    model = resolve_model(input.get("model"))
    async with record_usage(
        "llm.extractStrict", model, input.get("ledger"), deps.cost_ledger
    ) as recorder:
        system = (
            "You extract structured fields from text. Use only what the text states; "
            "never invent a value. Call the provided tool exactly once."
        )
        if input.get("instructions"):
            system += "\n\n" + input["instructions"]
        response = await (deps.structured or structured)(
            {
                "model": model,
                "system": system,
                "messages": [{"role": "user", "content": input["text"]}],
                "maxTokens": input.get("maxTokens", 1024),
                "schema": input["schema"],
                "toolName": input.get("toolName", "emit"),
            }
        )
        result: ExtractStrictResult = {"data": response["data"], "model": response["model"]}
        usage = await recorder.finish(response.get("usage"))
        # Enforce the JSON boundary for injected ports as well as built-in providers.
        json.dumps(result["data"], allow_nan=False)
        if not isinstance(result["data"], dict) or not validator.is_valid(result["data"]):
            raise ValueError(
                "llm.extractStrict: tool input does not match the requested object schema"
            )
        if usage is not None:
            result["usage"] = usage
        return result


@app.task(name="llm.extractStrict", retry=LLM_RETRY)
async def extract_strict(ctx: TaskContext, input: ExtractStrictInput) -> ExtractStrictResult:
    return await extract_strict_impl(ctx, input)
