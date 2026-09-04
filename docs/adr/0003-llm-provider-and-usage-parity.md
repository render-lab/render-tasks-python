# ADR-0003: Port the LLM provider and usage seams with the first two tasks

Status: Accepted. Date: 2026-09-04.

## Context

The issue-triage example needs classify and summarize. Both depend on provider
routing, prompt-based parsing, usage estimates, and optional ledger inputs.
Silently dropping ledger or gateway behavior would make the same JSON mean
different things across the sister repositories.

## Decision

Port these two task interfaces plus the supporting chat, pricing, and ledger
mechanism. Use the official async OpenAI and Anthropic SDKs with retries off.
Retain direct OpenAI, Anthropic, Google/Gemini compatibility routing, and explicit
LLM_BASE_URL gateways. Keys are chosen by provider and never read at import.
Preserve the TS default model; examples explicitly select the model they need.

Consume OpenAI's raw streaming chunks: its Python rich-parsing helper raises on
length/content-filter finishes, whereas the TS adapter returns assembled text.
Use Anthropic's final-message stream helper. Vendor models stay inside the adapter;
only plain JSON and typed injected functions cross the task interface.

Cost-record appends use the TS Redis key/record/TTL format. Validate ledger config
before provider spend. Append and cleanup failures after spend only warn. Use a
scoped Redis client with retries off and a minimal injected append interface;
ledger report/open operations remain outside this milestone. Price data is the
pinned TS snapshot and supports explicit overrides, not a live pricing promise.

Reject negative, boolean, and nonintegral count inputs before spend and reject
empty provider model identifiers. Record these explicit validation differences
in parity.json. Preserve null-as-default and zero values.

## Consequences

The pack has provider SDK and Redis dependencies, but importing it requires no
credentials or connections. The two tasks preserve useful existing behavior
without creating placeholder tasks. Hermetic tests cover real SDK request/stream
handling through MockTransport; live verification remains separately recorded.
