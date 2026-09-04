
## Core dependency

`render-lab-tasks-core` uses the same release workflow with the `pypi-core`
environment. Publish core before the batch-one vendor wheels that require it.
Core is registration-free: it has no Render dependency or `.tasks` module.
The ten new vendor packs are not release choices yet; their live validation is
tracked separately in docs/live-verification.md.
