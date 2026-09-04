# ADR-0016: ElevenLabs media delivery

Status: Accepted

## Context

ElevenLabs generates streamed binary audio but durable task boundaries accept JSON.
The pinned TS SDK ignores the search field passed to voices.getAll. Its media helper
validates a signed destination after generation and can expose a URL on transport failure.

## Decision

Use one-attempt async HTTP with explicit JSON mapping and bounded media streams.
Validate destinations and inline budgets before requesting generation. Close upstream
streams on overflow or cancellation and redact signed PUT transport errors. Keep the
pinned listVoices behavior and document the ignored search input. Dubbing URL sources
remain vendor-fetched, so local source headers/byte budgets do not apply to that path.

## Consequences

Actual TS SDK fixtures verify request fields, binary delivery, multipart forms, and
polling results. Additional tests verify source cleanup, credential separation, and
validation before charged generation. Live voice cloning and dubbing require resources
and credentials recorded in the testing backlog; hermetic evidence is not live evidence.
