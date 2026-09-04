"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import NotRequired, TypedDict


class GetInput(TypedDict):
    key: str


class GetResult(TypedDict):
    value: str | None


class SetInput(TypedDict):
    key: str
    value: str
    ttlSeconds: NotRequired[float]


class SetResult(TypedDict):
    ok: bool


class IncrInput(TypedDict):
    key: str
    by: NotRequired[float]


class IncrResult(TypedDict):
    value: float


class ExpireInput(TypedDict):
    key: str
    ttlSeconds: float


class ExpireResult(TypedDict):
    applied: bool


class DeleteInput(TypedDict):
    keys: list[str]


class DeleteResult(TypedDict):
    deleted: float


class LockInput(TypedDict):
    key: str
    token: str
    ttlSeconds: float


class LockResult(TypedDict):
    acquired: bool


class UnlockInput(TypedDict):
    key: str
    token: str


class UnlockResult(TypedDict):
    released: bool


class ListPushInput(TypedDict):
    key: str
    values: list[str]
    ttlSeconds: NotRequired[float]


class ListPushResult(TypedDict):
    length: float


class ListRangeInput(TypedDict):
    key: str
    start: NotRequired[float]
    stop: NotRequired[float]


class ListRangeResult(TypedDict):
    values: list[str]
