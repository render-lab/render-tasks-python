# Notion tasks for Python

<!-- verification:start -->
> **Experimental · Hosted verified · Python**
> 15/15 operations passed live checks, 15 on Render. Latest 2026-12-14. Results may predate this release.
> Hosted checks used a connector. Direct Notion authentication remains unverified. Check access to each page.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/notion/#verification)

**Before running these operations**

- `notion.appendBlock`, `notion.archivePage`, `notion.createComment`, `notion.createDatabase`, `notion.updateProperties`, `notion.upsertByProperty`, `notion.upsertPage` — Writes can change shared pages or notify collaborators. Test on a private page and check for an existing write before retrying.
<!-- verification:end -->

Install `render-lab-tasks-notion` and import the tasks and `app` from
`render_lab_tasks_notion.tasks`. Raw `*_impl` functions take injectable
`Deps(notion=...)`. The package root and Markdown helpers are registration-free.

`notion.listBlocks` returns top-level block IDs, plain text, child flags and a continuation cursor. Pass `pageId`, an optional positive `limit` (default 200), and an optional `startCursor`.

## Environment

`NOTION_TOKEN` is read lazily. The adapter pins Notion API `2025-09-03` and performs
one HTTP attempt. Durable task retries own backoff. Hosted writes used a private test page through a connector.

Database operations resolve the first data source. Query and comment results carry
continuation cursors; search and users collect up to their requested limit.
Upserts preserve the TS title/property matching and duplicate cleanup behavior.
Markdown supports headings, nested lists, to-dos, quotes, code, tables, inline
styles and links. Append/create requests split at 100 blocks; rich text splits at
2000 characters. `notion.pageToMarkdown` follows nested lists, to-dos and table
rows up to eight levels deep. Each child collection can require additional API
requests. The block count covers the top level. Paragraphs keep their blank
lines, and underscores inside identifiers such as `NOT_ON_PAGE` stay literal.

In 0.2.0, relation columns return the related page IDs present in the response
instead of `None`. An empty relation returns `[]`. To read fields from related
pages, query the related data source and join by ID. See
[the relation design](https://github.com/render-lab/render-tasks/blob/main/docs/adr/0030-notion-relations-return-page-ids.md).

Rich-text chunks count Unicode code points, preserving whole characters. The TS
implementation counts UTF-16 units and can split surrogate pairs; Python keeps
valid Unicode throughout the JSON boundary (ADR-0018).

## Installation

```sh
pip install render-lab-tasks-notion
```

## Uncertain delivery

`notion.appendBlock` runs with automatic task retries disabled.
A timeout can occur after the provider accepts a write. Check the destination
before retrying manually or replaying a parent workflow. A partial append may have written earlier chunks.
