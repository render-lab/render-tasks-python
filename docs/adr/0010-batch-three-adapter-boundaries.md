# ADR-0010: Batch-three adapter boundaries

Status: Accepted

## Context

Batch three ports 119 tasks from ten packs. Exa and LangSmith use TS SDKs;
the other adapters use REST. Copying Firecrawl cursor requests verbatim would
send the API key to a caller-selected host. LangSmith's example upsert checks
only the first N dataset rows, which can misclassify existing IDs as new.
Unbounded listExamples can also fetch an entire dataset inside one task.

## Decision

Continue ADR-0006's one-attempt HTTP adapters. Exa REST mappings follow exa-js
2.16.0; LangSmith mappings follow langsmith 0.8.1, including multipart example
uploads. Keep public task DTOs while avoiding SDK background retries and polls.
Shared fixtures record actual TS SDK calls; separate HTTP fixtures specify the
Python translation. API behavior remains subject to live verification.

Restrict authenticated Firecrawl cursor GETs to HTTPS api.firecrawl.dev, port
443, without URL credentials. Preserve the opaque path and query. Rejecting
other hosts before authentication is an intentional difference from TS.

LangSmith upsert queries the exact requested example IDs before partitioning
creates/updates. Its listExamples defaults to at most 1000 rows, with nextOffset
when full. Explicit limits retain their contract. Workspace headers apply to all
LangSmith requests; the TS hybrid omits them on its REST paths. Keep these
corrections visible in parity.json and the cross-repository testing issues.

## Consequences

No new vendor SDK dependencies. SDK capability probes and ignored read-backs are
not copied. Multipart support, API path aliases, regional routing, and permissions
need live checks. The source's other limitations remain documented per pack:
Shopify legacy REST/replay behavior, Firecrawl page slicing, LangSmith feedback
pagination, and evaluation review-count semantics. Ordinary terminal exceptions
still follow their pinned durable retry policies; they are not special SDK
non-retryable errors.

References inspected for the SDK-to-HTTP translation:

- [Exa create Webset](https://exa.ai/docs/websets/api/websets/create-a-webset)
- [LangSmith REST evaluation guide](https://docs.langchain.com/langsmith/run-evals-api-only)
- [LangSmith multipart client source](https://langsmith-sdk.readthedocs.io/en/stable/_modules/langsmith/client.html)
- Installed JS SDKs: exa-js 2.16.0 `dist/index.js`; langsmith 0.8.1 `dist/client.js`.
