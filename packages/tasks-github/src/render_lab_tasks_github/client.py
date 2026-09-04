"""The injected GitHub interface and its async REST adapter."""

import os
import re
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import quote

import httpx

from .types import IssueDTO


class GitHubPort(Protocol):
    async def list_issues(
        self, owner: str, repo: str, since_iso: str | None, limit: int
    ) -> list[IssueDTO]: ...

    async def add_labels(
        self, owner: str, repo: str, issue_number: int, labels: list[str]
    ) -> None: ...


@dataclass(frozen=True)
class GitHubDeps:
    github: GitHubPort


def parse_repo(repo: str) -> tuple[str, str]:
    match = re.fullmatch(r"([^/\s]+)/([^/\s]+)", repo.strip())
    if match is None:
        raise ValueError(f'Invalid repo "{repo}". Expected "owner/name".')
    return match[1], match[2]


def to_issue_dto(raw: dict[str, Any]) -> IssueDTO:
    labels = [label if isinstance(label, str) else label.get("name") for label in raw["labels"]]
    return {
        "number": raw["number"],
        "title": raw["title"],
        "body": raw.get("body") or "",
        "url": raw["html_url"],
        "labels": [label for label in labels if label],
        "createdAt": raw["created_at"],
        "author": (raw.get("user") or {}).get("login"),
    }


class GitHubClient:
    """Caller owns the injected HTTP client; construction reads no credentials."""

    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.http = http
        self.env = os.environ if env is None else env

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token := self.env.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _issues_url(self, owner: str, repo: str) -> str:
        return f"https://api.github.com/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/issues"

    async def list_issues(
        self, owner: str, repo: str, since_iso: str | None, limit: int
    ) -> list[IssueDTO]:
        issues: list[IssueDTO] = []
        page = 1
        while len(issues) < limit:
            params: dict[str, str | int] = {
                "state": "open",
                "sort": "created",
                "direction": "desc",
                "per_page": 100,
                "page": page,
            }
            if since_iso:
                params["since"] = since_iso
            response = await self.http.get(
                self._issues_url(owner, repo), params=params, headers=self._headers()
            )
            response.raise_for_status()
            for raw in response.json():
                if raw.get("pull_request") is not None:
                    continue
                issues.append(to_issue_dto(raw))
                if len(issues) == limit:
                    return issues
            if "next" not in response.links:
                break
            # Keep pagination on the configured GitHub endpoint; never forward
            # credentials to an arbitrary URL in a response header.
            page += 1
        return issues

    async def add_labels(self, owner: str, repo: str, issue_number: int, labels: list[str]) -> None:
        if not labels:
            return
        response = await self.http.post(
            f"{self._issues_url(owner, repo)}/{issue_number}/labels",
            json={"labels": labels},
            headers=self._headers(),
        )
        response.raise_for_status()


@asynccontextmanager
async def github_dependencies(deps: GitHubDeps | None) -> AsyncIterator[GitHubDeps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield GitHubDeps(github=GitHubClient(http))
