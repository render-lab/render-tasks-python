# ADR-0018: Preserve Unicode characters at text boundaries

Status: Accepted

## Context

The TS Notion Markdown adapter slices rich text at 2,000 UTF-16 code units.
A slice can bisect a supplementary character and produce an unpaired surrogate.
Python JSON HTTP encoding cannot safely transmit that invalid Unicode string.

## Decision

Count Python Unicode code points for Notion rich-text chunks and preserve whole
characters. Record this difference in parity metadata. Test the supplementary
character boundary separately from shared ASCII/BMP contract fixtures.

## Consequences

Text and styles remain intact. Chunk counts differ for supplementary characters;
1,001 emoji fit in one Python chunk. This is an intentional serialization
improvement, not a claim of byte-for-byte equivalence with TS.
