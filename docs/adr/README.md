# Architecture decisions

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-python-packages-and-registration.md) | Python packages and explicit registration | Accepted |
| [0002](0002-json-parity-and-rest-adapters.md) | Shared JSON contracts and async REST adapters | Accepted |
| [0003](0003-llm-provider-and-usage-parity.md) | LLM provider and usage parity | Accepted |
| [0004](0004-ledger-ttl-validation.md) | Reject ledger TTLs that round to zero | Accepted |
| [0005](0005-sdk-singleton-list-results.md) | Normalize singleton SDK list results in examples | Accepted |
| [0006](0006-shared-http-and-batch-contract-fixtures.md) | Shared HTTP and batch contract fixtures | Accepted |
| [0007](0007-current-jira-search-and-worker-uploads.md) | Current Jira search and Cloudflare Worker uploads | Accepted |
| [0008](0008-google-oauth-and-content-bounds.md) | Google OAuth and bounded content helpers | Accepted |
| [0009](0009-batch-two-rest-and-json-parity.md) | Batch-two REST and JSON parity | Accepted |
| [0010](0010-batch-three-adapter-boundaries.md) | Batch-three adapter boundaries | Accepted |
| [0011](0011-media-and-database-adapters.md) | Media validation and database adapters | Accepted |
| [0012](0012-postgres-native-placeholders.md) | Native PostgreSQL placeholders and JSON results | Accepted |
| [0013](0013-control-plane-and-model-rest-adapters.md) | Control-plane and model REST adapters | Accepted |

- [ADR-0014: Browser sessions and bounded artifacts](0014-browser-session-adapters-and-bounds.md)

- [ADR-0015: Cloudinary async transfers and signing](0015-cloudinary-async-transfer-and-signing.md)

- [ADR-0016: ElevenLabs media delivery](0016-elevenlabs-media-delivery.md)

- [ADR-0017: E2B async SDK and artifact limits](0017-e2b-async-sdk-and-artifact-limits.md)

- [0018: Preserve Unicode characters at text boundaries](0018-python-unicode-text-boundaries.md)

- [0019: Complete the Python LLM provider contract](0019-complete-llm-provider-contract.md)
| [0020](0020-python-trigger-runtime.md) | Registration-free Python trigger runtime | Accepted |
| [0021](0021-opt-in-core-response-retries.md) | Explicit core response retries | Accepted |
| [0022](0022-batched-package-releases.md) | Build once and publish in dependency order | Accepted |
| [0023](0023-shared-contracts-and-package-baselines.md) | Shared contracts and per-package compatibility baselines | Accepted |
| [0024](0024-render-sdk-1x-range.md) | Support every render 1.x from 1.0.1, tested at both ends | Accepted |
| [0025](0025-orchestrator-retries.md) | Retry individual operations in task orchestrators | Accepted |
| [0026](0026-task-verification.md) | Record verification per task and language | Accepted |
| [0027](0027-uncertain-writes.md) | Avoid automatic retries after uncertain writes | Accepted |
