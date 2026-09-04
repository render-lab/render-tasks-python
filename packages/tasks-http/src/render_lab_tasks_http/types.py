"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class PollMatchJsonEquals(TypedDict):
    path: str
    value: Json


type Json = str | float | bool | None | list[Json] | dict[str, Json]


class RequestInput(TypedDict):
    method: NotRequired[
        Literal["GET"] | Literal["POST"] | Literal["PUT"] | Literal["PATCH"] | Literal["DELETE"]
    ]
    url: str
    headers: NotRequired[dict[str, str]]
    query: NotRequired[dict[str, str]]
    body: NotRequired[Json | str]
    timeoutMs: NotRequired[float]


class RequestResult(TypedDict):
    status: float
    ok: bool
    headers: dict[str, str]
    body: str
    json: NotRequired[Json]


class PollInput(TypedDict):
    url: str
    method: NotRequired[Literal["GET"] | Literal["POST"]]
    headers: NotRequired[dict[str, str]]
    until: PollMatch
    intervalHintMs: NotRequired[float]


class PollMatch(TypedDict):
    status: NotRequired[float]
    jsonEquals: NotRequired[PollMatchJsonEquals]


class PollResult(TypedDict):
    status: float
    body: str
    json: NotRequired[Json]
    matched: Literal[True]


class GraphqlInput(TypedDict):
    url: str
    query: str
    variables: NotRequired[dict[str, Json]]
    headers: NotRequired[dict[str, str]]
    operationName: NotRequired[str]


class GraphqlResult(TypedDict):
    data: NotRequired[Json]
    errors: NotRequired[Json]


class PaginateInput(TypedDict):
    url: str
    query: NotRequired[dict[str, str]]
    headers: NotRequired[dict[str, str]]
    maxPages: NotRequired[float]
    itemsPath: NotRequired[str]


class PaginateResult(TypedDict):
    pages: list[Json]
    items: list[Json]
    count: float


class DownloadInput(TypedDict):
    url: str
    headers: NotRequired[dict[str, str]]


class DownloadResult(TypedDict):
    url: str
    status: float
    contentType: str
    base64: str
    bytes: float


class WebhookVerifyInput(TypedDict):
    payload: str
    signature: str
    secret: str
    algorithm: NotRequired[Literal["sha256"] | Literal["sha1"]]
    scheme: NotRequired[Literal["hex"] | Literal["base64"]]


class WebhookVerifyResult(TypedDict):
    valid: bool
