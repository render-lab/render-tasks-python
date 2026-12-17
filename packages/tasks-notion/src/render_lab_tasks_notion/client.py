"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal, Protocol, cast

import httpx
from render_lab_tasks_core.http import (
    HttpClient,
    enc,
    js_string,
    nullish,
    query,
    required,
)

from . import types as t
from .markdown import blocks_to_markdown, chunk_blocks, markdown_to_blocks, rich_text_to_plain


def simplify_property(prop: Any) -> t.PropertyValue:
    kind = prop.get("type")
    value = prop.get(kind)
    if kind in ("title", "rich_text"):
        return rich_text_to_plain(value or [])
    if kind == "checkbox":
        return bool(value)
    if kind in ("select", "status"):
        return (value or {}).get("name")
    if kind == "multi_select":
        return [v["name"] for v in value or []]
    if kind == "date":
        return (value or {}).get("start")
    if kind in ("people", "relation"):
        return [v["id"] for v in value or []]
    if kind in ("number", "url", "email", "phone_number", "created_time", "last_edited_time"):
        return cast(t.PropertyValue, value)
    return None


def page(raw: Any) -> t.PageDTO:
    properties: dict[str, t.PropertyValue] = {}
    title = ""
    for key, prop in (raw.get("properties") or {}).items():
        value = simplify_property(prop)
        properties[key] = value
        if prop.get("type") == "title" and isinstance(value, str):
            title = value
    return {
        "id": raw["id"],
        "url": nullish(raw.get("url"), ""),
        "title": title,
        "properties": properties,
        "createdTime": nullish(raw.get("created_time"), ""),
        "lastEditedTime": nullish(raw.get("last_edited_time"), ""),
    }


def comment(raw: Any) -> t.CommentDTO:
    parent = raw.get("parent") or {}
    kind: Literal["page_id", "block_id"] = (
        "block_id" if parent.get("type") == "block_id" else "page_id"
    )
    return {
        "id": raw["id"],
        "parentType": kind,
        "parentId": nullish(parent.get(kind), ""),
        "text": rich_text_to_plain(raw.get("rich_text") or []),
        "createdTime": nullish(raw.get("created_time"), ""),
        "lastEditedTime": nullish(raw.get("last_edited_time"), ""),
    }


def build_property(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        return {"rich_text": [{"type": "text", "text": {"content": value}}]}
    if isinstance(value, bool):
        return {"checkbox": value}
    if isinstance(value, int | float):
        return {"number": value}
    if isinstance(value, list):
        return {"multi_select": [{"name": js_string(v)} for v in value]}
    return value


def build_properties(properties: t.SimpleProperties) -> dict[str, Any]:
    return {key: build_property(value) for key, value in properties.items() if value is not None}


def with_title(title: str, key: str, properties: t.SimpleProperties) -> dict[str, Any]:
    return {
        key: {"title": [{"type": "text", "text": {"content": title}}]},
        **build_properties({k: v for k, v in properties.items() if k != key}),
    }


def window(name: str, page_size: float | None, limit: float) -> tuple[int, int]:
    if page_size is not None and (
        isinstance(page_size, bool) or not 1 <= page_size <= 100 or int(page_size) != page_size
    ):
        raise ValueError(f"notion.{name} pageSize must be an integer between 1 and 100.")
    if isinstance(limit, bool) or not limit >= 1 or int(limit) != limit:
        raise ValueError(f"notion.{name} limit must be a positive integer.")
    return int(nullish(page_size, 100)), int(limit)


class Port(Protocol):
    async def append_block(self, input: t.AppendBlockInput) -> t.AppendBlockResult: ...
    async def archive_page(self, input: t.ArchivePageInput) -> t.ArchivePageResult: ...
    async def create_comment(self, input: t.CreateCommentInput) -> t.CommentDTO: ...
    async def create_database(self, input: t.CreateDatabaseInput) -> t.CreateDatabaseResult: ...
    async def get_page(self, input: t.GetPageInput) -> t.PageDTO: ...
    async def list_blocks(self, input: t.ListBlocksInput) -> t.ListBlocksResult: ...
    async def list_comments(self, input: t.ListCommentsInput) -> t.ListCommentsResult: ...
    async def list_users(self, input: t.ListUsersInput) -> list[t.UserDTO]: ...
    async def page_to_markdown(self, input: t.PageToMarkdownInput) -> t.PageToMarkdownResult: ...
    async def query_data_source(self, input: t.QueryDataSourceInput) -> t.QueryDataSourceResult: ...
    async def query_database(self, input: t.QueryDatabaseInput) -> list[t.PageDTO]: ...
    async def search(self, input: t.SearchInput) -> list[t.SearchResultDTO]: ...
    async def update_properties(self, input: t.UpdatePropertiesInput) -> t.PageDTO: ...
    async def upsert_by_property(
        self, input: t.UpsertByPropertyInput
    ) -> t.UpsertByPropertyResult: ...
    async def upsert_page(self, input: t.UpsertPageInput) -> t.PageDTO: ...


@dataclass(frozen=True)
class Deps:
    notion: Port


# Fetch only the child types consumed by blocks_to_markdown. In particular,
# never traverse unrelated child pages or databases.
_RENDER_CHILDREN = {"bulleted_list_item", "numbered_list_item", "to_do", "table"}
_MAX_NESTING_DEPTH = 8


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.api = HttpClient(
            http,
            "https://api.notion.com/v1",
            auth=lambda: {
                "Authorization": "Bearer " + required(self.env, "NOTION_TOKEN"),
                "Notion-Version": "2025-09-03",
            },
            label="Notion API",
        )

    async def _source(self, database_id: str) -> str:
        raw = await self.api.call("/databases/" + enc(database_id))
        sources = raw.get("data_sources") or []
        if not sources or not sources[0].get("id"):
            raise ValueError(f'Database "{database_id}" has no data sources.')
        return str(sources[0]["id"])

    async def _collect(
        self,
        path: str,
        params: dict[str, Any],
        limit: float,
        page_size: int = 100,
        cursor: str | None = None,
        post: bool = False,
    ) -> tuple[list[Any], bool, str | None]:
        out: list[Any] = []
        has_more = False
        next_cursor = None
        while len(out) < limit:
            payload = {**params, "page_size": min(page_size, limit - len(out))}
            if cursor:
                payload["start_cursor"] = cursor
            raw = (
                await self.api.call(path, method="POST", body=payload)
                if post
                else await self.api.call(path + "?" + query(payload))
            )
            out.extend(raw["results"])
            has_more = bool(raw.get("has_more"))
            next_cursor = raw.get("next_cursor")
            if not has_more or not next_cursor:
                break
            cursor = next_cursor
        return out[: max(0, int(limit))], has_more, next_cursor

    async def _query(
        self,
        source: str,
        filter: Any,
        sorts: Any,
        limit: float,
        size: int = 100,
        cursor: str | None = None,
    ) -> tuple[list[Any], bool, str | None]:
        params = {
            key: value
            for key, value in (("filter", filter), ("sorts", sorts))
            if value is not None and value is not False
        }
        return await self._collect(
            "/data_sources/" + enc(source) + "/query", params, limit, size, cursor, True
        )

    async def query_database(self, input: t.QueryDatabaseInput) -> list[t.PageDTO]:
        source = await self._source(input["databaseId"])
        rows, _, _ = await self._query(
            source, input.get("filter"), input.get("sorts"), nullish(input.get("limit"), 50)
        )
        return [page(row) for row in rows]

    async def query_data_source(self, input: t.QueryDataSourceInput) -> t.QueryDataSourceResult:
        size, limit = window(
            "queryDataSource", input.get("pageSize"), nullish(input.get("limit"), 50)
        )
        rows, more, cursor = await self._query(
            input["dataSourceId"],
            input.get("filter"),
            input.get("sorts"),
            limit,
            size,
            input.get("startCursor"),
        )
        return {"pages": [page(row) for row in rows], "hasMore": more, "nextCursor": cursor}

    async def _create(
        self, database: str, properties: dict[str, Any], markdown: str | None
    ) -> t.PageDTO:
        chunks = chunk_blocks(markdown_to_blocks(markdown)) if markdown else []
        source = await self._source(database)
        raw = await self.api.call(
            "/pages",
            method="POST",
            body={
                "parent": {"data_source_id": source},
                "properties": properties,
                **({"children": chunks[0]} if chunks else {}),
            },
        )
        created = page(raw)
        for chunk in chunks[1:]:
            await self._append(created["id"], chunk)
        return created

    async def _update(self, id: str, properties: dict[str, Any]) -> t.PageDTO:
        return page(
            await self.api.call(
                "/pages/" + enc(id), method="PATCH", body={"properties": properties}
            )
        )

    async def upsert_page(self, input: t.UpsertPageInput) -> t.PageDTO:
        title_key = nullish(input.get("titleProperty"), "Name")
        props = with_title(input["title"], title_key, nullish(input.get("properties"), {}))
        found = await self.query_database(
            {
                "databaseId": input["databaseId"],
                "filter": {"property": title_key, "title": {"equals": input["title"]}},
                "limit": 1,
            }
        )
        if found:
            return await self._update(found[0]["id"], props)
        return await self._create(input["databaseId"], props, input.get("markdown"))

    async def upsert_by_property(self, input: t.UpsertByPropertyInput) -> t.UpsertByPropertyResult:
        filter = {
            "property": input["matchProperty"],
            nullish(input.get("matchType"), "rich_text"): {"equals": input["matchValue"]},
        }

        async def find() -> list[t.PageDTO]:
            rows, _, _ = await self._query(input["dataSourceId"], filter, None, 10, 10)
            return sorted([page(row) for row in rows], key=lambda p: p["createdTime"])

        props = build_properties(nullish(input.get("properties"), {}))
        found = await find()
        if found:
            result = await self._update(found[0]["id"], props) if props else found[0]
            return {**result, "created": False, "matched": len(found), "deduped": False}
        created = await self._create(
            input["databaseId"],
            with_title(
                nullish(input.get("title"), input["matchValue"]),
                nullish(input.get("titleProperty"), "Name"),
                nullish(input.get("properties"), {}),
            ),
            input.get("markdown"),
        )
        after = await find()
        if len(after) > 1:
            canonical = next((p for p in after if p["id"] != created["id"]), after[0])
            if canonical["id"] != created["id"]:
                result = await self._update(canonical["id"], props) if props else canonical
                await self.archive_page({"pageId": created["id"]})
                return {**result, "created": False, "matched": len(after), "deduped": True}
        return {**created, "created": True, "matched": 1, "deduped": False}

    async def _append(self, id: str, children: list[Any]) -> int:
        if not children:
            return 0
        raw = await self.api.call(
            "/blocks/" + enc(id) + "/children", method="PATCH", body={"children": children}
        )
        return len(raw["results"])

    async def append_block(self, input: t.AppendBlockInput) -> t.AppendBlockResult:
        appended = 0
        for chunk in chunk_blocks(markdown_to_blocks(input["markdown"])):
            appended += await self._append(input["pageId"], chunk)
        return {"pageId": input["pageId"], "appended": appended}

    async def _markdown_children(self, block_id: str, depth: int) -> list[Any]:
        rows: list[Any] = []
        cursor = None
        while True:
            raw = await self.api.call(
                "/blocks/"
                + enc(block_id)
                + "/children"
                + ("?" + query({"start_cursor": cursor}) if cursor else "")
            )
            rows.extend(raw["results"])
            cursor = raw.get("next_cursor") if raw.get("has_more") else None
            if not cursor:
                break
        if depth < _MAX_NESTING_DEPTH:
            for block in rows:
                kind = block.get("type")
                if kind in _RENDER_CHILDREN and block.get("has_children") and block.get("id"):
                    children = await self._markdown_children(block["id"], depth + 1)
                    block.setdefault(kind, {})["children"] = children
        return rows

    async def page_to_markdown(self, input: t.PageToMarkdownInput) -> t.PageToMarkdownResult:
        rows = await self._markdown_children(input["pageId"], 0)
        return {"markdown": blocks_to_markdown(rows), "blocks": len(rows)}

    async def get_page(self, input: t.GetPageInput) -> t.PageDTO:
        return page(await self.api.call("/pages/" + enc(input["pageId"])))

    async def search(self, input: t.SearchInput) -> list[t.SearchResultDTO]:
        rows, _, _ = await self._collect(
            "/search",
            {key: input.get(key) for key in ("query", "filter") if input.get(key) is not None},
            nullish(input.get("limit"), 50),
            post=True,
        )
        return [
            {
                "id": row["id"],
                "title": rich_text_to_plain(row.get("title") or [])
                if row.get("object") == "database"
                else page(row)["title"],
                "url": nullish(row.get("url"), ""),
                "object": nullish(row.get("object"), "page"),
            }
            for row in rows
        ]

    async def archive_page(self, input: t.ArchivePageInput) -> t.ArchivePageResult:
        raw = await self.api.call(
            "/pages/" + enc(input["pageId"]), method="PATCH", body={"archived": True}
        )
        return {"id": raw["id"], "archived": True}

    async def update_properties(self, input: t.UpdatePropertiesInput) -> t.PageDTO:
        return await self._update(input["pageId"], build_properties(input["properties"]))

    async def create_database(self, input: t.CreateDatabaseInput) -> t.CreateDatabaseResult:
        raw = await self.api.call(
            "/databases",
            method="POST",
            body={
                "parent": {"type": "page_id", "page_id": input["parentPageId"]},
                "title": [{"type": "text", "text": {"content": input["title"]}}],
                "initial_data_source": {"properties": input["properties"]},
            },
        )
        return {"id": raw["id"], "url": nullish(raw.get("url"), "")}

    async def list_users(self, input: t.ListUsersInput) -> list[t.UserDTO]:
        rows, _, _ = await self._collect("/users", {}, nullish(input.get("limit"), 100))
        return [
            {
                "id": row["id"],
                "name": nullish(row.get("name"), ""),
                "type": nullish(row.get("type"), ""),
            }
            for row in rows
        ]

    async def create_comment(self, input: t.CreateCommentInput) -> t.CommentDTO:
        if ("text" in input) == ("richText" in input):
            raise ValueError("notion.createComment requires either text or richText, but not both.")
        rich = (
            [{"type": "text", "text": {"content": input["text"]}}]
            if "text" in input
            else input["richText"]
        )
        if not rich:
            raise ValueError("notion.createComment requires non-empty comment content.")
        parent = input["parent"]
        payload = (
            {"page_id": parent["pageId"]}
            if parent["type"] == "page_id"
            else {"block_id": parent["blockId"]}
        )
        return comment(
            await self.api.call(
                "/comments", method="POST", body={"parent": payload, "rich_text": rich}
            )
        )

    async def list_blocks(self, input: t.ListBlocksInput) -> t.ListBlocksResult:
        limit = nullish(input.get("limit"), 200)
        if type(limit) is not int or limit < 1:
            raise ValueError("notion.listBlocks limit must be a positive integer.")
        rows, more, cursor = await self._collect(
            "/blocks/" + enc(input["pageId"]) + "/children",
            {},
            limit,
            cursor=input.get("startCursor"),
        )
        blocks: list[t.BlockDTO] = []
        for row in rows:
            kind = row.get("type") or ""
            blocks.append(
                {
                    "id": row.get("id") or "",
                    "type": kind,
                    "text": rich_text_to_plain((row.get(kind) or {}).get("rich_text") or []),
                    "hasChildren": bool(row.get("has_children")),
                }
            )
        return {"blocks": blocks, "hasMore": more, "nextCursor": cursor}

    async def list_comments(self, input: t.ListCommentsInput) -> t.ListCommentsResult:
        size, limit = window("listComments", input.get("pageSize"), nullish(input.get("limit"), 50))
        rows, more, cursor = await self._collect(
            "/comments", {"block_id": input["blockId"]}, limit, size, input.get("startCursor")
        )
        return {"comments": [comment(row) for row in rows], "hasMore": more, "nextCursor": cursor}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(notion=Client(http))


NotionPort = Port
NotionClient = Client
NotionDeps = Deps
