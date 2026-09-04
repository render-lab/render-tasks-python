"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type Json = str | float | bool | None | list[Json] | dict[str, Json]


class JiraIssue(TypedDict):
    key: str
    summary: str
    status: str
    url: str


class CreateIssueInput(TypedDict):
    projectKey: str
    summary: str
    description: NotRequired[str]
    issueType: NotRequired[str]
    labels: NotRequired[list[str]]


class CreateIssueResult(TypedDict):
    id: str
    key: str
    url: str


class TransitionInput(TypedDict):
    issueKey: str
    to: str


class TransitionResult(TypedDict):
    issueKey: str
    to: str


class CommentInput(TypedDict):
    issueKey: str
    body: str


class CommentResult(TypedDict):
    issueKey: str
    commentId: str


class JqlInput(TypedDict):
    jql: str
    limit: NotRequired[float]


class JiraIssueDetail(TypedDict):
    key: str
    summary: str
    status: str
    assignee: str | None
    issueType: str
    url: str


class GetIssueInput(TypedDict):
    issueKey: str


class UpdateIssueInput(TypedDict):
    issueKey: str
    fields: dict[str, Json]


class UpdateIssueResult(TypedDict):
    key: str
    updated: Literal[True]


class AssignIssueInput(TypedDict):
    issueKey: str
    accountId: str


class AssignIssueResult(TypedDict):
    key: str
    assigned: Literal[True]


class ListTransitionsInput(TypedDict):
    issueKey: str


class JiraTransition(TypedDict):
    id: str
    name: str
    toStatus: str


class LinkIssuesInput(TypedDict):
    type: str
    inwardIssue: str
    outwardIssue: str


class LinkIssuesResult(TypedDict):
    linked: Literal[True]


class AddAttachmentInput(TypedDict):
    issueKey: str
    filename: str
    content: str


class AddAttachmentResult(TypedDict):
    id: str
    filename: str
