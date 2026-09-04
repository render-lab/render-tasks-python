# ADR-0009: Batch-two REST and JSON parity

Status: Accepted

## Context

The next ten packs add 99 task names. Sanity uses a TS SDK, several text/file
surfaces lack bounds, and MIME construction and UTF-16 slicing have Python-specific
failure modes. Matching names alone would not establish compatibility.

## Decision

Reuse the typed DTO port and one-attempt HTTPX adapter pattern (ADR-0006). Preserve
TS retries and task inputs/results, including no-input gmail.listLabels and the
Resend console fallback/injected inbox. Preserve arbitrary Sanity/Strapi document
fields as JSON dictionaries rather than closed TypedDicts.

Translate Sanity SDK calls using its installed source and official
[mutation](https://www.sanity.io/docs/http-reference/mutation),
[document](https://www.sanity.io/docs/http-reference/doc), and
[asset](https://www.sanity.io/docs/http-reference/assets) APIs. Record SDK calls in
TS fixtures and assert the corresponding REST requests independently. Use POST
for GROQ queries, disable CDN/retries, and send the actual ifRevisionID patch
guard (the TS port passes ifRevisionId as a commit option rather than a patch).

Intentional corrections: JSON Salesforce writes declare application/json;
HTTP downloads and Drive inline text reject outputs above 1 MiB; Drive MIME headers
and Gmail headers reject CR/LF injection. Drive rejects multipart-boundary collisions.
Gmail body caps count UTF-16 units but drop a split pair instead of returning a lone
surrogate, and invalid nonnegative-integer limits fail locally. Salesforce result
byte limits must be positive integers at most 4,000,000. Asset upload base64 must
be valid Python base64 (TS Buffer decoding is more permissive); its inherited
2 MiB cap is preserved, separate from the future media-contract surface.

## Consequences

Fixtures expose corrections explicitly; they do not imply live API acceptance.
The TS signature checks' lack of replay protection, write duplication risks under
inherited retries, finite pagination, and missing Resend inbox remain documented
limitations. Core 0.1.1 must precede these packages when publishing is authorized.
