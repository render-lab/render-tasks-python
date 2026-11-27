# Working on Render Tasks for Python

This is the Python sister implementation of render-lab/render-tasks. Read
proposal.md, docs/adr/, and parity.json before expanding the task surface.

- Keep one operation per file with both wrapped task and injectable async *_impl.
- Context comes first. Wrapped functions accept JSON inputs only; dependencies
  are implementation-only keyword arguments. Use ctx.run for durable chaining.
- Export tasks and the pack app through .tasks. Keep package __init__.py inert.
- Preserve registered names and JSON field names from the pinned TS reference.
- Return plain JSON DTOs. Read credentials only when executing an operation.
- Own vendor retry policies in retry.py. Default task clients have no HTTP/vendor retry loops.
  Core exposes explicit caller-configured bounded response retries (ADR-0021);
  task packs must not enable these by default.
- SDK dependency is `render>=1.0.1,<2`, tested at both ends (ADR-0024). Do not vendor or wrap its registry.
- Vendor-first package boundaries; core and media contracts stay registration-free.
- Hermetic tests use injected interfaces or MockTransport; no secrets or network.
- Update package READMEs, example .env.example, parity.json, and verification
  evidence when applicable. Unit tests are not live verification.
- Record non-obvious architectural decisions in a new ADR and add it to the index.
- Run uv run ruff check ., uv run ruff format --check ., uv run mypy,
  uv run pytest, and uv run python scripts/check_wheels.py before finishing.
- Commit in small logical chunks. Do not add Co-authored-by trailers.

Do not create placeholder distributions for unported packs. Do not publish
packages or send live vendor writes merely to run tests.

## Cross-language changes

Use the PR checklist and [sync guide](docs/cross-language-sync.md) when changing
shared behavior. Link the sister-repo implementation or remaining porting work.
Keep shared fixtures byte-identical and run their tests in both languages.
Record a package's checked TypeScript revision in its `parity.json` entry as
`typescriptCommit`; do not advance the global historical baseline for one pack.
Update `sharedContract` hashes only after reviewing the expected behavior.
