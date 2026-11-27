# ADR-0001: Independently installable packs with explicit registration

Status: Accepted. Date: 2026-09-04. The exact `render==1.0.1` pin is superseded by
[ADR-0024](0024-render-sdk-1x-range.md).

## Context

The TS packs register by importing their root into a shared SDK registry.
Python render 1.0.1 instead supports composing Workflows objects, and importing
a Python submodule executes its parent __init__.py. Eager root exports would
violate the registration-free webhook contract.

## Decision

Use a uv monorepo with one distribution and src layout per pack, Python 3.12+,
Hatchling builds, and render==1.0.1 as a regular dependency. A pack's `.tasks`
module exports its task definitions and app. Application startup explicitly
combines apps with Workflows.from_workflows. Package roots are inert.
Each operation owns its wrapper and injectable raw implementation. Wrappers
expose only context and input, keeping dependency objects out of task schemas.

Prefer separate import names such as render_lab_tasks_github over a shared
namespace package: installations and ownership remain obvious. Reject a single
umbrella distribution because consumers need independent dependencies/releases.
Do not introduce a custom registration framework or a global app in tasks-core.

## Consequences

Users write one explicit composition statement. Webhook-only consumers can
import a future submodule without registering task functions. Published wheels
must be tested separately from the workspace. Exact SDK pins make upgrades
coordinated; loosen them only when a tested compatibility policy replaces them.
