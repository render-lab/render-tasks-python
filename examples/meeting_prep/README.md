# Meeting preparation

A three-pack composition: read up to ten calendar events, find up to five Drive
files, and optionally save a Gmail draft containing their titles and links.
The default dry run performs the reads and returns the briefing without creating
a draft. It never sends mail. Results are one page; no full-calendar guarantee.

```sh
uv sync --all-packages --locked
render workflows dev --env-file .env.local -- uv run python -m examples.meeting_prep.main
render workflows tasks runs start meetings.prepareBriefing --local \
  --input='[{"timeMin":"2026-09-04T00:00:00Z","timeMax":"2026-09-05T00:00:00Z","driveQuery":"trashed = false","dryRun":true}]'
```

Copy variable names from `.env.example` into an ignored `.env.local`. Grant only
the Google permissions needed for Calendar reads, Drive metadata reads, and Gmail
compose if creating drafts. To save a draft, set dryRun=false and supply `to`.

Hermetic tests exercise child dispatch and the SDK singleton-list normalization.
Real Google accounts, local CLI, hosted execution, and draft creation have not been
verified. Future Render-DX hosting belongs to the shared taskpack-test/testing
project in docs/live-verification.md.
