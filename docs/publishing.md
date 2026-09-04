# Packaging and releases

GitHub, Slack, and LLM starter packs were published to PyPI at 0.1.0 on
2026-09-04 with explicit release authorization. The repository remains internal.
See the [verification tracker](verification-tracker.md) for release runs and
checks against the published packages.
The license is MIT, with copyright held by Render Lab as specified in the
TypeScript publishing plan. The root LICENSE is mirrored into each package
so independently built sdists and wheels carry the full notice. Keep these
copies synchronized when updating the notice.

## Configure PyPI Trusted Publishing

All three publishers below were registered under R4ph_t on 2026-09-04 and
successfully used for the initial uploads. These instructions also document
pending publisher setup for future packs.

Create an individual PyPI account, verify its email, and enable two-factor
authentication. Open [account publishing](https://pypi.org/manage/account/publishing/)
and add three pending GitHub publishers, one for each project name:

- `render-lab-tasks-github`
- `render-lab-tasks-slack`
- `render-lab-tasks-llm`

Use these same values for all three:

| PyPI field | Value |
| --- | --- |
| Owner | `render-lab` |
| Repository name | `render-tasks-python` |
| Workflow name | `publish.yml` |


Set **Environment name** according to the package:

| PyPI project name | Environment name |
| --- | --- |
| `render-lab-tasks-github` | `pypi` |
| `render-lab-tasks-slack` | `pypi-slack` |
| `render-lab-tasks-llm` | `pypi-llm` |
| `render-lab-tasks-core` | `pypi-core` |

PyPI pending publishers cannot share the same owner/repository/workflow/environment
combination across different new projects. Separate environments distinguish the
three publishers while retaining one release workflow. Keep an existing GitHub
pack entry using `pypi`; no need to delete and recreate it. This restriction differs
from attaching a publisher to multiple already-existing projects.

The workflow field is just the filename, not `.github/workflows/publish.yml`.
No API token or password is needed in GitHub. Pending publishers do not reserve
names; project creation happens on first upload. All three names were unregistered
when checked on 2026-09-04. See the official
[pending publisher guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

The three GitHub release environments permit `main` and require review by `R4ph-t`.
Admins can bypass environment rules using GitHub's explicit override. An authorized
human should review the built artifacts before approving a publication.

## Rehearse a release

Use [Prepare or publish a Python package](https://github.com/render-lab/render-tasks-python/actions/workflows/publish.yml).
Select `main`, one package, and its expected metadata version. Leave `publish`
unchecked (the default). This runs the full test suite on Python 3.12–3.14, then
builds the selected sdist and wheel. The wheel is installed and checked in a
clean environment, and those exact artifacts are retained for 14 days.
The publish job is skipped during rehearsal.

CLI equivalent:

```sh
gh workflow run publish.yml --repo render-lab/render-tasks-python --ref main \
  -f package=render-lab-tasks-github -f version=0.1.0 -f publish=false
```

Local artifact validation:

```sh
uv build --all-packages --out-dir dist
uv run python scripts/check_wheels.py --dist-dir dist
```

Without `--dist-dir`, the checker builds fresh artifacts in a temporary directory.
It verifies independent installs, dependency resolution, inert roots, typing
metadata, task exports, and combined registration. The release workflow builds
once and publishes the same checked files in a separate OIDC-enabled job.

## Publish an authorized release

1. Confirm the public release and package ownership. MIT metadata and license
   files are included; the three publishers are already configured.
2. Choose each package's version and release scope. Update install instructions
   only when the package is available. Version numbers do not imply TS parity.
3. Dispatch the same workflow on `main` with the chosen package/version and
   `publish=true`. Review that run's commit and artifacts, then approve its
   pending package-specific environment deployment in GitHub.
4. Verify installation from PyPI in a fresh environment and rerun the composition
   example using published packages. Record evidence in the verification tracker.

Each invocation handles one distribution, so releases can progress independently.
A failed upload is not automatically skipped: inspect PyPI before retrying, since
an upload can partially succeed and released filenames cannot be reused.

[Trusted Publishing documentation](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
describes the short-lived credentials supplied by GitHub OIDC. Registry tokens
must never be stored in repository files.

## Core dependency

`render-lab-tasks-core==0.1.0` was published on 2026-09-04. It uses the same release workflow with the `pypi-core`
environment. Publish core before the batch-one vendor wheels that require it.
Core is registration-free: it has no Render dependency or `.tasks` module.
The ten new vendor packs are not release choices yet; their live validation is
tracked separately in docs/live-verification.md.
