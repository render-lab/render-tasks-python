"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class ContentTypeDTOFieldsItem(TypedDict):
    id: str
    name: str
    type: str
    required: bool
    localized: bool


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]

type ContentfulQuery = dict[str, str | float | bool | list[str | float]]


class EntryDTO(TypedDict):
    id: str
    type: Literal["Entry"]
    contentType: str | None
    version: float
    publishedVersion: float | None
    createdAt: str | None
    updatedAt: str | None
    fields: JsonObject


class AssetDTO(TypedDict):
    id: str
    type: Literal["Asset"]
    version: float
    publishedVersion: float | None
    createdAt: str | None
    updatedAt: str | None
    fields: JsonObject


class ContentTypeDTO(TypedDict):
    id: str
    name: str
    displayField: str | None
    fields: list[ContentTypeDTOFieldsItem]


class EntryCollection(TypedDict):
    items: list[EntryDTO]
    total: float
    skip: float
    limit: float


class AssetCollection(TypedDict):
    items: list[AssetDTO]
    total: float
    skip: float
    limit: float


class ContentTypeCollection(TypedDict):
    items: list[ContentTypeDTO]
    total: float
    skip: float
    limit: float


class GetEntriesInput(TypedDict):
    query: NotRequired[ContentfulQuery]


class GetEntryInput(TypedDict):
    id: str


class CreateEntryInput(TypedDict):
    contentType: str
    fields: JsonObject
    entryId: NotRequired[str]


class UpdateEntryInput(TypedDict):
    id: str
    version: float
    fields: JsonObject


class PublishEntryInput(TypedDict):
    id: str
    version: float


class UnpublishEntryInput(TypedDict):
    id: str
    version: float


class DeleteEntryInput(TypedDict):
    id: str


class GetAssetsInput(TypedDict):
    query: NotRequired[ContentfulQuery]


class CreateAssetInput(TypedDict):
    fields: JsonObject
    assetId: NotRequired[str]
    processLocales: NotRequired[list[str]]


class PublishAssetInput(TypedDict):
    id: str
    version: float


class GetContentTypesInput(TypedDict):
    query: NotRequired[ContentfulQuery]


class DeleteEntryResult(TypedDict):
    id: str
    deleted: Literal[True]
