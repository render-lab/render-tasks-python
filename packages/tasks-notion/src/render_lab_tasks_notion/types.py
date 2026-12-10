"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict


class BlockCommentParent(TypedDict):
    type: Literal["block_id"]
    blockId: str


class PageCommentParent(TypedDict):
    type: Literal["page_id"]
    pageId: str


class NotionRichTextInputText(TypedDict):
    content: str


type PropertyValue = str | float | bool | list[str] | None


class PageDTO(TypedDict):
    id: str
    url: str
    title: str
    properties: dict[str, PropertyValue]
    createdTime: str
    lastEditedTime: str


class QueryDatabaseInput(TypedDict):
    databaseId: str
    filter: NotRequired[Any]
    sorts: NotRequired[Any]
    limit: NotRequired[float]


class QueryDataSourceInput(TypedDict):
    dataSourceId: str
    filter: NotRequired[Any]
    sorts: NotRequired[Any]
    pageSize: NotRequired[float]
    startCursor: NotRequired[str]
    limit: NotRequired[float]


class QueryDataSourceResult(TypedDict):
    pages: list[PageDTO]
    hasMore: bool
    nextCursor: str | None


type SimpleProperties = dict[str, PropertyValue | dict[str, Any]]


class UpsertPageInput(TypedDict):
    databaseId: str
    title: str
    titleProperty: NotRequired[str]
    properties: NotRequired[SimpleProperties]
    markdown: NotRequired[str]


class AppendBlockInput(TypedDict):
    pageId: str
    markdown: str


class AppendBlockResult(TypedDict):
    pageId: str
    appended: float


class PageToMarkdownInput(TypedDict):
    pageId: str


class PageToMarkdownResult(TypedDict):
    markdown: str
    blocks: float


class GetPageInput(TypedDict):
    pageId: str


class SearchInput(TypedDict):
    query: NotRequired[str]
    filter: NotRequired[Any]
    limit: NotRequired[float]


class SearchResultDTO(TypedDict):
    id: str
    title: str
    url: str
    object: str


class UpdatePropertiesInput(TypedDict):
    pageId: str
    properties: SimpleProperties


class CreateDatabaseInput(TypedDict):
    parentPageId: str
    title: str
    properties: dict[str, Any]


class CreateDatabaseResult(TypedDict):
    id: str
    url: str


class ArchivePageInput(TypedDict):
    pageId: str


class ArchivePageResult(TypedDict):
    id: str
    archived: Literal[True]


class ListUsersInput(TypedDict):
    limit: NotRequired[float]


class UserDTO(TypedDict):
    id: str
    name: str
    type: str


class NotionRichTextInput(TypedDict):
    type: Literal["text"]
    text: NotionRichTextInputText
    plain_text: NotRequired[str]


class CreateCommentInput(TypedDict):
    parent: PageCommentParent | BlockCommentParent
    text: NotRequired[str]
    richText: NotRequired[list[NotionRichTextInput]]


class CommentDTO(TypedDict):
    id: str
    parentType: Literal["page_id"] | Literal["block_id"]
    parentId: str
    text: str
    createdTime: str
    lastEditedTime: str


class ListCommentsInput(TypedDict):
    blockId: str
    pageSize: NotRequired[float]
    startCursor: NotRequired[str]
    limit: NotRequired[float]


class ListCommentsResult(TypedDict):
    comments: list[CommentDTO]
    hasMore: bool
    nextCursor: str | None


class UpsertByPropertyInput(TypedDict):
    dataSourceId: str
    databaseId: str
    matchProperty: str
    matchValue: str
    matchType: NotRequired[
        Literal["rich_text"]
        | Literal["title"]
        | Literal["url"]
        | Literal["email"]
        | Literal["number"]
    ]
    title: NotRequired[str]
    titleProperty: NotRequired[str]
    properties: NotRequired[SimpleProperties]
    markdown: NotRequired[str]


class UpsertByPropertyResult(PageDTO):
    created: bool
    matched: float
    deduped: bool


class ListBlocksInput(TypedDict):
    pageId: str
    limit: NotRequired[int]
    startCursor: NotRequired[str]


class BlockDTO(TypedDict):
    id: str
    type: str
    text: str
    hasChildren: bool


class ListBlocksResult(TypedDict):
    blocks: list[BlockDTO]
    hasMore: bool
    nextCursor: str | None
