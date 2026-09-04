from typing import NotRequired, TypedDict


class IssueDTO(TypedDict):
    number: int
    title: str
    body: str
    url: str
    labels: list[str]
    createdAt: str
    author: str | None


class ListNewIssuesInput(TypedDict):
    repo: str
    sinceISO: NotRequired[str]
    limit: NotRequired[int | None]


class ApplyLabelsInput(TypedDict):
    repo: str
    issueNumber: int
    labels: list[str]


class ApplyLabelsResult(TypedDict):
    issueNumber: int
    labels: list[str]
