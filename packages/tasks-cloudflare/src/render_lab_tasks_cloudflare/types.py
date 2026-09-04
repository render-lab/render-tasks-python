"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class PurgeCacheInput(TypedDict):
    zoneId: NotRequired[str]
    everything: NotRequired[bool]
    files: NotRequired[list[str]]


class PurgeCacheResult(TypedDict):
    zoneId: str
    purged: bool


class DnsUpsertInput(TypedDict):
    zoneId: NotRequired[str]
    type: Literal["A"] | Literal["AAAA"] | Literal["CNAME"] | Literal["TXT"] | Literal["MX"]
    name: str
    content: str
    ttl: NotRequired[float]
    proxied: NotRequired[bool]


class DnsUpsertResult(TypedDict):
    recordId: str
    name: str


class DeployWorkerInput(TypedDict):
    accountId: NotRequired[str]
    scriptName: str
    script: str


class DeployWorkerResult(TypedDict):
    scriptName: str
    deployed: bool


class ListDnsRecordsInput(TypedDict):
    zoneId: NotRequired[str]
    type: NotRequired[str]
    name: NotRequired[str]


class DnsRecord(TypedDict):
    id: str
    type: str
    name: str
    content: str
    proxied: bool


class DeleteDnsRecordInput(TypedDict):
    zoneId: NotRequired[str]
    recordId: str


class DeleteDnsRecordResult(TypedDict):
    id: str
    deleted: bool


class WorkersKvPutInput(TypedDict):
    accountId: NotRequired[str]
    namespaceId: NotRequired[str]
    key: str
    value: str


class WorkersKvPutResult(TypedDict):
    key: str
    stored: bool


class WorkersKvGetInput(TypedDict):
    accountId: NotRequired[str]
    namespaceId: NotRequired[str]
    key: str


class WorkersKvGetResult(TypedDict):
    key: str
    value: str | None
