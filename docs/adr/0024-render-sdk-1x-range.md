# ADR-0024: Support every render 1.x from 1.0.1, tested at both ends

Status: Accepted. Date: 2026-11-27.

## Context

ADR-0001 pinned `render==1.0.1` and said to loosen the pin only when a tested
compatibility policy replaced it. The pin now blocks real installs: an app on
`render==1.11.0` (the public Workflows examples pin it) cannot install any pack,
because pip will not hold two versions of `render`. Python has one copy of a
distribution per environment, so the pin protects nothing that a range would lose.

render 1.11 is additive for packs: `TaskContext` gains a read-only `metadata`
property, and a private callback model moved module. Task registration,
`Workflows.from_workflows` and `ctx.run` are unchanged.

## Decision

Every pack requires `render>=1.0.1,<2`. The lock file resolves the newest 1.x, so
CI runs ruff, mypy, pytest and the wheel checks against it. A second CI job installs
`render==1.0.1` over the same environment and repeats mypy and pytest, so the floor
stays honest. The test contexts in `render-lab-test-utils` expose `metadata` on every
1.x, and tests that touch private SDK modules import from both locations.

## Consequences

Apps choose their render 1.x; packs install next to it. Raising the floor is a
deliberate change, made when a pack needs a newer SDK feature. render 2.0 needs a
new decision. If the floor job is dropped, the `>=1.0.1` claim is untested.
