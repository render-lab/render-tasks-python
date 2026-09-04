# Packaging and release preparation

The first two packs build successfully but are not published to PyPI. This
repository is internal, matching the TypeScript source repository. Do not assume
GitHub visibility or repository creation authorizes public distribution.

Build all distribution artifacts:

```sh
uv build --all-packages
uv run python scripts/check_wheels.py
```

The wheel checker builds through sdists, verifies each pack installs without the
other pack or editable workspace, checks py.typed and dependencies, and verifies
both apps compose after a combined installation.

Before a first release:

1. Confirm intended distribution visibility, package names, ownership, and license.
2. Choose versions and update package READMEs with the actual install commands.
3. Set up a PyPI project or pending Trusted Publisher for each distribution.
4. Add a GitHub Actions publishing workflow with OIDC and an appropriate release
   environment; run it only for an explicitly authorized release.
5. Build/test the exact release commit. Publish dependencies before dependents.
6. Verify new installs from the registry in a clean environment and update the
   parity/verification records. Independent version numbers do not imply parity.

Do not place registry tokens in repository files. See
[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
