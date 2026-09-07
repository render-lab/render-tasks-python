# ADR-0022: Build once and publish packages in dependency order

Status: Accepted

## Context

The original release workflow handled four starter distributions individually.
Releasing the complete catalog that way repeats the same version matrix and
artifact verification 51 times and makes dependency order a manual concern.

## Decision

Keep `publish.yml` so the existing trusted publisher identities remain valid.
Accept a single distribution, comma-separated names, or `all`. Validate names
and optional expected versions from package metadata. Build and independently
verify all candidate wheels once, then record selected artifacts and SHA-256
hashes in a manifest. Publish only those checked bytes.

Compute dependency tiers from workspace requirements; reject cycles and depths
beyond the workflow's three tiers. Complete each tier before starting the next.
Each distribution keeps its own PyPI project and GitHub environment; preserve
existing names and use `pypi-<pack>` for new bindings. Restrict new environments
to main with the same required reviewer as the existing release environments.
Canceling the workflow prevents additional publish jobs from starting.

## Consequences

One authorized release can cover the catalog without duplicating test work.
Subset releases require omitted prerequisites to exist on PyPI at their planned
versions. Recovery compares existing PyPI file hashes to the checked manifest and
only uploads missing files. Conflicting or unexpected files stop publication. Publication remains separate
from live vendor verification and does not mark E2E evidence complete.
