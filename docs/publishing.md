# Packaging and releases

The source inventory contains 51 distributions. All 47 newly ported distributions
were published at 0.1.0 on 2026-09-09. Core and LLM were already available at 0.1.1;
GitHub and Slack's complete ports are now published at 0.1.1 too. See the
[verification tracker](verification-tracker.md) for release and installation evidence.

MIT metadata and a complete LICENSE are included in every wheel and sdist.
Package versions and dependencies come from their pyproject.toml files.

## Trusted publisher configuration

The release identity is GitHub owner `render-lab`, repository
`render-tasks-python`, workflow **`publish.yml`**. Each PyPI project uses a unique
GitHub environment. Existing identities are preserved:

| Project | Environment |
| --- | --- |
| render-lab-tasks-github | pypi |
| render-lab-tasks-slack | pypi-slack |
| render-lab-tasks-llm | pypi-llm |
| render-lab-tasks-core | pypi-core |

The [new-publisher plan](release-publishers.md) lists the 47 additional active bindings.
New environments match the existing rules: deployments from main, reviewed by
R4ph-t. No long-lived PyPI token is stored in GitHub or this repository.

For a new project, register its pending publisher under
[PyPI account publishing](https://pypi.org/manage/account/publishing/).
A pending publisher does not reserve the name; first upload creates the project
and converts it to an active publisher. See the
[official guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

PyPI may limit the number of pending publishers per account. During this catalog
release the limit was three. Register up to the available limit, publish those
packages through their protected environments, and continue after their publishers
become active. Do not remove existing publishers or weaken environment rules to
work around the limit.

## Prepare or publish

Use [Prepare or publish Python packages](https://github.com/render-lab/render-tasks-python/actions/workflows/publish.yml).
Select main and pass `all`, one distribution name, or comma-separated names.
An optional expected version is supported for a single-package release.

```sh
# Rehearse the complete catalog without uploading.
gh workflow run publish.yml --repo render-lab/render-tasks-python --ref main \
  -f package=all -f publish=false

# Publish after authorization; existing environment rules still apply.
gh workflow run publish.yml --repo render-lab/render-tasks-python --ref main \
  -f package=all -f publish=true
```

The workflow checks Python 3.12–3.14, then builds all sdists/wheels once and tests
independent installation, inert roots, webhook imports, typing metadata, and
combined registration. The selected artifact hashes and commit are recorded in
`release-manifest.json`. Artifacts are retained for 14 days.

Before publishing a subset, the workflow checks that every omitted workspace
prerequisite has its planned version (wheel and sdist) available on PyPI.
Publishing uses three dependency tiers computed from workspace requirements.
Each package job selects exactly its checked wheel and sdist, verifies their
hashes, and publishes via OIDC. A failed prerequisite tier stops downstream
publication. Workflow cancellation prevents new publish jobs from starting.

```sh
# Inspect package/version/environment/tier assignments.
uv run python scripts/release.py plan

# Build and verify local release candidates.
uv build --all-packages --out-dir dist
uv run python scripts/check_wheels.py --dist-dir dist
```

Review a pending deployment against the run's commit and checked artifacts, then
approve it through the existing environment review mechanism. Do not weaken the
rules to avoid an approval. The user's explicit release authorization determines
whether publication is authorized; preparation alone does not authorize upload.

## Verify and recover

After publishing, compare each PyPI version's artifact SHA-256 values with the
checked manifest. Install exact versions from PyPI in a fresh environment without
workspace paths or local wheel links; run imports, composition, and the hermetic
tests against those installed packages. Record the release run and evidence.

The staging step compares existing PyPI artifact hashes to the retained manifest.
Matching files are omitted from the upload; missing files are published. An
already complete matching release skips uploading. A conflicting hash or an
unexpected artifact stops the job. This does not use blind `skip-existing`.
After a failure, rerun the failed jobs against their retained, checked artifacts.
A new run must reproduce the same hashes for any already published version.
Published files cannot be overwritten. Never delete a project as a retry strategy.

Publication does not establish live vendor permissions, API compatibility, or
hosted durability. Keep those checks in the existing testing backlog.
