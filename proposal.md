# A Python sister repository for Render Tasks

Status: three published starter packs; three ten-pack batches complete; batch four has three of ten packs implemented (343 tasks total), 2026-09-04.

## Purpose and baseline

Make every Render Tasks package available as an independently installable Python
distribution. Start with a small proven subset, then expand through usable releases.
Keep the TypeScript repository maintained; Python is a sister implementation.

The initial reference is `render-lab/render-tasks` at
`45f9c2d44bd28e01ae9813e0d2ff56ee6c533816`: 51 package directories, comprising
47 task packs with 518 cataloged tasks and four registration-free supporting
packages, plus 21 example workflows. Track this snapshot rather than promising
parity with an indefinitely moving branch.

## Repository and distributions

Use a Python monorepo with a uv workspace. Every package has a pyproject.toml,
src layout, typed public interface, tests, README, and separately built wheel
and source distribution. The root is development tooling, not an umbrella package.

| TypeScript | Python distribution | Import |
| --- | --- | --- |
| @render-lab/tasks-github | render-lab-tasks-github | render_lab_tasks_github |
| @render-lab/tasks-slack | render-lab-tasks-slack | render_lab_tasks_slack |
| @render-lab/tasks-llm | render-lab-tasks-llm | render_lab_tasks_llm |
| @render-lab/tasks-core | render-lab-tasks-core | render_lab_tasks_core |
| @render-lab/media-contract | render-lab-media-contract | render_lab_media_contract |
| @render-lab/triggers | render-lab-triggers | render_lab_triggers |
| @render-lab/test-utils | render-lab-test-utils | render_lab_test_utils |

Keep vendor packs, capability packs, and first-party packs aligned with the
TypeScript taxonomy. Distribution names are provisional until PyPI publication.
Start with Python 3.12+ and test supported versions in CI.

## Task interface and registration

Keep registered task names and JSON field names shared across languages:
`github.listNewIssues` accepts `sinceISO`, while the Python export is
`list_new_issues` and its raw implementation is `list_new_issues_impl`.
Use typed dictionaries and ordinary JSON-compatible values across task calls.
Vendor response objects, dates, bytes, and clients must be converted internally.

Each pack exports a Workflows object and task definitions through its `.tasks`
module. Applications combine those objects explicitly with
`Workflows.from_workflows(...)` and start the combined application.
Package roots stay inert so a future `.webhooks` import does not register tasks
or require credentials. Python imports execute parent __init__.py files.

Keep one operation per file. Export the wrapped task and an async raw implementation
with context first and injected dependencies. Only the implementation accepts
dependencies; the registered wrapper exposes context plus JSON input.
Implementations that orchestrate must use ctx.run for durable child runs.

The Render SDK is a normal Python dependency with an explicit tested compatibility
policy. Begin with render==1.0.1; broaden support only after testing. Python has
no npm peer-dependency equivalent, and the TS duplicate-registry explanation
must not be copied as if it were Python's dependency model.

## Behavior worth preserving

- Credentials are lazy and documented per package and example.
- Durable retries own retry behavior. HTTP/vendor clients do not retry internally.
- Every vendor owns its retry policy and DTO mapping.
- LLM model identifiers stay provider-prefixed.
- Media uses the shared contract, URL or signed PUT handoffs, and the 1 MiB
  decoded-inline limit. Port the supporting contract before media tasks.
- The test suite is hermetic; live tests are explicitly opted into.
- Core remains registration-free generic mechanism. Extract it when the first
  implementations demonstrate a shared need, not as an empty dependency.

Use async HTTPX for the initial small REST surfaces. Python vendor SDKs can be
introduced behind injected interfaces where they reduce complexity. The choice
of SDK need not match TypeScript, but observable behavior should.

## Delivery sequence

| Milestone | Deliverable | Evidence required |
| --- | --- | --- |
| Two-pack foundation | GitHub listNewIssues/applyLabels, Slack postMessage, issue-digest example | Separate wheel installs, combined registration, duplicate detection, chained composition, lazy imports |
| First published workflow | Add LLM classify/summarize and port issue-triage | PyPI installation and a real Render run; live writes only when explicitly authorized |
| Starter pack completion | Complete GitHub/Slack/LLM, add HTTP/scrape and triggers/webhooks | Contract coverage for every task claimed complete, polling/retry verification |
| Broader coverage | Vendor and first-party packs ordered by dependencies and example demand | Each wave enables a working example and records parity |
| Specialized completion | Remaining media, browser/sandbox, database and agent behavior | Bounded resources, serialization, and replay behavior demonstrated |

The initial two-pack milestone deliberately ships a subset of each pack. Do not
publish placeholders for all 51 packages or describe the starter packs as complete.
The issue-digest example can demonstrate GitHub reads and Slack console fallback
before LLM support exists. It does not replace the later issue-triage milestone.

Before scaling out, prove retry behavior with a controlled local probe. A happy
path and an in-process fake context do not establish durability, checkpoint
replay, exactly-once side effects, or production readiness.

## Parity and drift

Maintain a machine-readable manifest keyed by registered task name. Record the
TS reference commit, Python package/export, implementation status, contract-test
status, live verification, and intentional differences. Include all baseline
packages and tasks so coverage has a denominator.

Port behavioral fixtures as JSON for both languages to consume. Explicitly test
missing versus null fields, empty lists, Python-versus-JS truthiness, timestamp
strings, pagination after PR filtering, retry milliseconds, and UTF-8 byte limits.
For generated LLM output, compare parsing/validation with fake responses rather
than expecting identical model output.

The TS catalog helps inventory names but is not yet an authoritative JSON schema:
some inputType entries currently report TaskContext. Review input declarations
and implementation behavior before deriving contracts from it.

Initially TS is the behavioral reference. Track changes against a pinned commit
and review parity updates in each release. A bug discovered while porting should
be recorded and fixed deliberately, not copied blindly or silently diverged.
Longer term, shared fixtures can become the cross-language contract.

## Packaging, releases, and docs

Use independent package versions. Version numbers do not imply cross-language
parity. Build wheels and sdists, install each in a clean environment outside the
workspace, and verify required dependencies and py.typed files. A uv lockfile
does not replace correct published dependency metadata.

Use GitHub Actions OIDC Trusted Publishing for PyPI, including pending publishers
for first releases. Publish dependencies before dependents, and verify clean
installs afterward. Configure the publishing account and names when release-ready;
creating this repository does not publish packages.

Keep one product catalog with language availability and language-specific examples.
The existing Astro website can remain TypeScript; Python does not require a second
website. The website integration follows initial package validation.

## Decisions and next work

Record implemented architecture in Python-specific ADRs. The existing TS-only POC
ADR remains the historical scope of that repository. Pending decisions include
the ongoing parity cadence and how shared fixtures are distributed between
repositories.

The GitHub/Slack foundation, LLM classify/summarize, and issue-triage composition
now pass local and hosted Render verification. CI is active on Python 3.12–3.14,
and all three starter packs were published to PyPI at 0.1.0 on 2026-09-04.
Fresh PyPI installs pass the 103-test suite, including composition tests. MIT
licensing matches the TypeScript publishing plan. Next, build shared parity
fixtures. Batch 1 now covers ten additional task packs (93 tasks); see
[the batch plan](docs/porting-batches.md) and [verification](docs/verification-tracker.md).
Production restart/replay needs separate verification.

## References

- [Render Python SDK](https://render.com/docs/workflows-sdk-python)
- [uv workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- [Python package names](https://packaging.python.org/en/latest/discussions/distribution-package-vs-import-package/)
- [Python import behavior](https://docs.python.org/3/reference/import.html)
- [PyPI first-release Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)


Batch 3 implements another ten packs (119 tasks), bringing registered-task coverage
to 316/518 and the workspace to 34 distributions. See the batch plan for remaining
packs and ADR-0010 for cursor safety, LangSmith pagination, and REST translations.
Batch 3 remains unpublished and has no live vendor verification.
