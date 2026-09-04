"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Never, NotRequired, TypedDict


class SentryIssue(TypedDict):
    id: str
    shortId: str
    title: str
    culprit: str
    level: str
    count: float
    permalink: str
    firstSeen: str
    lastSeen: str
    status: str


class ListNewErrorsInput(TypedDict):
    project: str
    query: NotRequired[str]
    limit: NotRequired[float]


class GetIssueInput(TypedDict):
    issueId: str


class ResolveIssueInput(TypedDict):
    issueId: str


class ResolveResult(TypedDict):
    issueId: str
    status: str


class AssignIssueInput(TypedDict):
    issueId: str
    assignee: str


class AssignResult(TypedDict):
    issueId: str
    assignee: str


class SentryEvent(TypedDict):
    id: str
    eventId: str
    message: str
    title: str
    dateCreated: str
    culprit: str
    stacktrace: str
    tags: dict[str, str]


class SentryProject(TypedDict):
    id: str
    slug: str
    name: str


class GetLatestEventInput(TypedDict):
    issueId: str


class IgnoreIssueInput(TypedDict):
    issueId: str


class AddCommentInput(TypedDict):
    issueId: str
    text: str


class CommentResult(TypedDict):
    id: str


class ListEventsInput(TypedDict):
    issueId: str
    limit: NotRequired[float]


type ListProjectsInput = dict[str, Never]
