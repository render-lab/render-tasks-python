"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class MergeRequest(TypedDict):
    iid: float
    title: str
    state: str
    webUrl: str
    sourceBranch: str
    targetBranch: str


class ListMergeRequestsInput(TypedDict):
    project: str
    state: NotRequired[Literal["opened"] | Literal["merged"] | Literal["closed"]]
    limit: NotRequired[float]


class MergeWhenGreenInput(TypedDict):
    project: str
    iid: float


class MergeResult(TypedDict):
    iid: float
    merged: bool
    state: str


class CreateIssueInput(TypedDict):
    project: str
    title: str
    description: NotRequired[str]
    labels: NotRequired[list[str]]


class CreateIssueResult(TypedDict):
    iid: float
    url: str


class CommentInput(TypedDict):
    project: str
    iid: float
    body: str
    kind: NotRequired[Literal["issue"] | Literal["merge_request"]]


class CommentResult(TypedDict):
    iid: float
    noteId: float


class CreateMergeRequestInput(TypedDict):
    project: str
    sourceBranch: str
    targetBranch: str
    title: str
    description: NotRequired[str]


class GetMergeRequestInput(TypedDict):
    project: str
    iid: float


class Pipeline(TypedDict):
    id: float
    status: str
    webUrl: str


class TriggerPipelineInput(TypedDict):
    project: str
    ref: str


class GetPipelineStatusInput(TypedDict):
    project: str
    id: float


class Issue(TypedDict):
    iid: float
    title: str
    state: str
    webUrl: str


class GetIssueInput(TypedDict):
    project: str
    iid: float


class CloseIssueInput(TypedDict):
    project: str
    iid: float


class CloseIssueResult(TypedDict):
    iid: float
    state: str
