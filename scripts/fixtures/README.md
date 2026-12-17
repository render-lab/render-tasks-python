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

## Complete port

The committed batches contain **728 task scenarios**. Batch-four files cover all
ten infrastructure/media/database packs; batch-five files cover Agent, Notion,
Stripe, Twilio, and the expanded GitHub/Slack/LLM surfaces. Run each with:

```sh
node scripts/check_ts_contracts.cjs /path/to/render-tasks /path/to/typescript --check batch5-agent
```

For a `realSdk` fixture batch, pass the installed vendor module as the final
argument. Verified modules: Pinecone 8.0.0, Replicate 1.4.0, Browserbase 2.15.0,
Cloudinary 2.10.0, ElevenLabs 2.58.0, Twilio 6.0.2, Stripe 17.7.0, Notion 5.23.1,
and Octokit REST 22.0.1 (`dist-src/index.js`). E2B uses an injected asynchronous
SDK boundary. LLM and Agent use injected completions/decisions, preserving the
actual task's prompts and orchestration. These modules are verification tools,
not production Python dependencies.

`webhooks.json` has **195 vectors across all 23 adapters**: valid and malformed
signatures, body tampering, credential mismatch, clock shifts, key rotation,
and event mapping. Reproduce with the same pinned checkout and compiler:

```sh
node scripts/check_ts_webhooks.cjs /path/to/render-tasks /path/to/typescript --check /path/to/twilio
```

The test module adds verification-time credential changes and a fresh-process
check that importing every webhook subpath does not load Render. Static-secret
schemes intentionally cannot detect body changes; some source HMAC schemes do
not reject replay. Those inherited limits remain in the testing backlog.

## Review of the current package baselines

The per-package TypeScript revision `4c35ca04c222ee73d855820f82473fead7872c59`
covers the 47 task packs and four supporting libraries. Notion additionally
pins `58cbe57a9318cb602137f3ad91553d5cbe4db713` for nested read failures
and retry checks. The historical global
pin remains the starting point for the original batches. For `batch4-render`,
`batch5-agent` and `batch5-notion`, check out the package pin instead.
Use the Notion SDK module path as the last argument for the Notion batch.
The SDK mocks expect CommonJS without an extra default import wrapper. This review compared
520 registered names and effective retries, replayed 728 stored task cases
and 195 webhook vectors, and ran both languages' offline suites. The checked
changes include the zero-retry Agent loop and the paragraph boundary in the
Notion output. For Notion and Slack, use the shared contracts in `contracts/`
for current behavior.

Seven legacy cases in `batch5-slack.json` predate Slack GET requests and
external file uploads. Keep those responses for historical replay only.
The shared Slack contract exercises all ten operations with the current
transport. Registry and fixture checks do not prove live vendor behavior.
