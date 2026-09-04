# Batch 1 cross-language fixtures

`batch1.json` stores JSON inputs and fake vendor responses for every registered
task in the first ten-pack batch. `expected` is evaluated from the actual pinned
TypeScript raw implementation and adapter by `check_ts_contracts.cjs`. The loader
stubs task registration, HTTP, and the SDK boundary; it does not transpile TS into
production Python or make vendor calls. SDK method names and arguments are recorded.

Reproduce against a checkout at `parity.json`'s sourceCommit:

```sh
node scripts/check_ts_contracts.cjs /path/to/render-tasks /path/to/typescript
```

The second path is a TypeScript compiler module (verified with TypeScript 5.9.3
installed in a temporary tools directory). Use `--update` only when deliberately
refreshing reviewed expectations. SDK-backed fixture `pythonRequests` entries are
reviewed translations of the recorded SDK arguments, verified against
`@hubspot/api-client` 12.0.1 and `@linear/sdk` 40.0.0. Refresh them deliberately when
an input changes; they are not generated from the Python implementation.

Python package tests reuse these fixtures through `tests/batch_contracts.py`.
The harness checks task outputs, HTTP methods/URLs/bodies/auth headers, or GraphQL
variables. Multipart boundary entropy is normalized. UTC clock values are fixed
for HubSpot. No credential in these fixtures is a real secret.

These checks do not prove vendor account permissions, current endpoint support,
real HTTP integration, durable replay, or exactly-once writes. Those need separate
live verification. TypeScript's inherited limitations stay visible in pack READMEs.

ADR-0007 documents current-API corrections for Jira JQL and Cloudflare Worker
uploads. Their explicit `pythonRequests` / `pythonExpected` overrides describe
intentional deviations; `expected` remains the actual pinned TypeScript result.
Multipart requests are parsed into named parts with content types and filenames.

## Later batches

`batch2.json` covers 99 tasks in 115 scenarios. `batch3.json` covers 119 tasks
in 171 scenarios, with explicit source retry policies and error branches.

```sh
node scripts/check_ts_contracts.cjs /path/to/render-tasks /path/to/typescript --check batch2
node scripts/check_ts_contracts.cjs /path/to/render-tasks /path/to/typescript --check batch3
```

Batch-three Exa and LangSmith SDK calls are stubbed at their structural seams.
`pythonRequests` and `pythonResponses` specify independently reviewed HTTP
translations, including LangSmith multipart inputs/outputs. The source SDKs were
exa-js 2.16.0 and langsmith 0.8.1. These fixtures do not establish the correctness
of every hidden SDK operation or current vendor support. ADR-0010 lists deliberate
Python differences; focused edge tests cover those without changing TS baselines.

`check_exa_transport.cjs /path/to/exa-js/dist/index.js` additionally verifies the
Exa HTTP fixtures through the real SDK request builders (verified with 2.16.0),
with network requests replaced. This catches defaults hidden below the structural
SDK seam, including search content limits and answer model/stream defaults.
