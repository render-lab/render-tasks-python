"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class IssueRef(TypedDict):
    id: str
    identifier: str
    url: str
    title: str


class CreateIssueInput(TypedDict):
    teamId: str
    title: str
    description: NotRequired[str]
    assigneeId: NotRequired[str]
    labelIds: NotRequired[list[str]]
    priority: NotRequired[Literal[0] | Literal[1] | Literal[2] | Literal[3] | Literal[4]]
    projectId: NotRequired[str]
    stateId: NotRequired[str]


class MoveIssueInput(TypedDict):
    issueId: str
    stateId: str


class CommentInput(TypedDict):
    issueId: str
    body: str


class CommentResult(TypedDict):
    commentId: str
    issueId: str
    url: str


class ListCycleIssuesInput(TypedDict):
    teamId: str
    cycleId: NotRequired[str]
    limit: NotRequired[float]


class LinkPRInput(TypedDict):
    issueId: str
    prUrl: str
    title: NotRequired[str]


class LinkPRResult(TypedDict):
    issueId: str
    attachmentId: str
    url: str


class IssueDetail(IssueRef):
    state: str | None
    assignee: str | None
    priority: float


class GetIssueInput(TypedDict):
    id: str


class SearchIssuesInput(TypedDict):
    query: NotRequired[str]
    teamId: NotRequired[str]
    state: NotRequired[str]
    assigneeId: NotRequired[str]
    limit: NotRequired[float]


class AssignIssueInput(TypedDict):
    issueId: str
    assigneeId: str


class SetPriorityInput(TypedDict):
    issueId: str
    priority: Literal[0] | Literal[1] | Literal[2] | Literal[3] | Literal[4]


class AddLabelInput(TypedDict):
    issueId: str
    labelId: str


class ListTeamsInput(TypedDict):
    limit: NotRequired[float]


class TeamRef(TypedDict):
    id: str
    key: str
    name: str


class CreateProjectInput(TypedDict):
    name: str
    teamIds: list[str]
    description: NotRequired[str]


class ProjectRef(TypedDict):
    id: str
    name: str
    url: str
