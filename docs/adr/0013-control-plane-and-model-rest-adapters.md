# ADR-0013: Control-plane and model REST adapters

Status: Accepted

## Context

Render's TS adapter adds in-process HTTP retries, and Replicate's installed SDK
also retries requests despite its pack comment claiming otherwise. Pinecone uses
SDK translations for data-plane defaults and response fields. Python already
requires one durable retry owner and direct HTTP adapters at tested seams.

## Decision

Keep Python transports at one attempt, preserving each task's durable policy.
Render provisioning checkpoints the wrapped ensureService child via ctx.run,
then polls the returned deploy ID. Diagnostic log messages are actually clipped
to their UTF-8 byte budget; TS's drop-one-line heuristic can leave oversized logs.
Other source reconcile limitations and pre-read progress message strings remain.

Translate Pinecone REST requests against the actual pinned SDK's fetch seam,
including its __default__ namespace, paginationToken, API version 2026-04,
and bulk import errorMode/integrationId mapping. Do not infer those defaults
from task signatures. Preserve the source mapping of string record counts to null.

Use Replicate's JSON HTTP routes without its hidden retry loops or file-output
streams. Preserve shared media DTOs and apply strict media-contract validation.
Byte limits should interrupt downloads as they stream rather than after buffering
an unbounded response. Keep media-contract itself registration-free and network-free.

## Consequences

Runtime wire behavior and valid DTOs are fixture-tested; hidden transport retries
and ineffective log limits are intentional deviations. Test resources, name lookup
races, import quotas, and provider-specific media limits still need live evidence.
Pinecone API reference: https://docs.pinecone.io/reference/api/2026-04/data-plane/start_import
