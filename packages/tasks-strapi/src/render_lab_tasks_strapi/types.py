"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class UploadInputRef(TypedDict):
    uid: str
    documentId: str
    field: str


class StrapiQueryPagination(TypedDict):
    page: NotRequired[float]
    pageSize: NotRequired[float]
    start: NotRequired[float]
    limit: NotRequired[float]
    withCount: NotRequired[bool]


type JsonPrimitive = str | float | bool | None

type JsonValue = JsonPrimitive | list[JsonValue] | dict[str, JsonValue]

type JsonObject = dict[str, JsonValue]

type StrapiDocument = JsonObject


class MediaFile(TypedDict):
    id: float
    name: str
    url: str
    mime: str | None
    size: float | None
    alternativeText: str | None
    caption: str | None


class StrapiQuery(TypedDict):
    filters: NotRequired[JsonObject]
    fields: NotRequired[list[str]]
    sort: NotRequired[str | list[str]]
    populate: NotRequired[str | list[str] | JsonObject]
    pagination: NotRequired[StrapiQueryPagination]
    status: NotRequired[Literal["draft"] | Literal["published"]]
    locale: NotRequired[str]


class FindInput(TypedDict):
    pluralApiId: str
    query: NotRequired[StrapiQuery]


class FindResult(TypedDict):
    data: list[StrapiDocument]
    meta: JsonObject


class FindOneInput(TypedDict):
    pluralApiId: str
    documentId: str
    query: NotRequired[StrapiQuery]


class FindOneResult(TypedDict):
    data: StrapiDocument | None
    meta: JsonObject


class CreateInput(TypedDict):
    pluralApiId: str
    data: JsonObject
    query: NotRequired[StrapiQuery]


class UpdateInput(TypedDict):
    pluralApiId: str
    documentId: str
    data: JsonObject
    query: NotRequired[StrapiQuery]


class WriteResult(TypedDict):
    data: StrapiDocument
    meta: JsonObject


class DeleteInput(TypedDict):
    pluralApiId: str
    documentId: str


class DeleteResult(TypedDict):
    documentId: str
    deleted: Literal[True]


class UploadInput(TypedDict):
    base64: str
    contentType: str
    filename: str
    ref: NotRequired[UploadInputRef]


class FindMediaInput(TypedDict):
    query: NotRequired[StrapiQuery]


class DeleteMediaInput(TypedDict):
    id: float
