# ADR-0019: Complete the Python LLM provider contract

Status: Accepted

## Context

The starter pack covered classification and summaries. Full coverage adds forced
tool output, embeddings, skill loading, and cost reporting. TS embeddings
resolve a Google endpoint but select OpenAI credentials, unlike its chat adapter.

## Decision

Reuse the Python chat router for embeddings and structured output, including its
provider-specific credentials. Preserve TS non-streaming OpenAI-compatible tool
requests and streaming Anthropic requests. Reject non-object structured tool
results at the JSON boundary. Preserve normalized stop reasons on chat results.
Keep skill text resolution inert and separate from its registered task wrapper.
Cost reports group by a tuple of task/model, avoiding concatenated-key collisions.

## Consequences

Google embedding calls receive Google keys. This deliberately corrects the TS
credential mismatch; neither implementation is live-verified here. Forced tool
output still requires callers to validate application-specific meaning. Raw
implementations remain injectable, and ledger-bound helpers use `ctx.run`.
