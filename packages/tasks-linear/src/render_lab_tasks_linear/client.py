"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, nullish, pick, required

from . import types as t

REF = "id identifier url title"
DETAIL = REF + " state { name } assignee { displayName } priority"


def to_ref(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {k: raw[k] for k in ("id", "identifier", "url", "title")}


def to_detail(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        **to_ref(raw),
        "state": (raw.get("state") or {}).get("name"),
        "assignee": (raw.get("assignee") or {}).get("displayName"),
        "priority": raw["priority"],
    }


class Port(Protocol):
    async def add_label(self, input: t.AddLabelInput) -> t.IssueDetail: ...
    async def assign_issue(self, input: t.AssignIssueInput) -> t.IssueDetail: ...
    async def comment_on_issue(self, input: t.CommentInput) -> t.CommentResult: ...
    async def create_issue(self, input: t.CreateIssueInput) -> t.IssueRef: ...
    async def create_project(self, input: t.CreateProjectInput) -> t.ProjectRef: ...
    async def get_issue(self, input: t.GetIssueInput) -> t.IssueDetail: ...
    async def link_pr(self, input: t.LinkPRInput) -> t.LinkPRResult: ...
    async def list_cycle_issues(self, input: t.ListCycleIssuesInput) -> list[t.IssueRef]: ...
    async def list_teams(self, input: t.ListTeamsInput) -> list[t.TeamRef]: ...
    async def move_issue(self, input: t.MoveIssueInput) -> t.IssueRef: ...
    async def search_issues(self, input: t.SearchIssuesInput) -> list[t.IssueDetail]: ...
    async def set_priority(self, input: t.SetPriorityInput) -> t.IssueDetail: ...


@dataclass(frozen=True)
class Deps:
    linear: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            "https://api.linear.app/graphql",
            auth=lambda: {"authorization": required(self.env, "LINEAR_API_KEY")},
            label="Linear API",
        )

    async def _graphql(self, query_text: str, variables: Mapping[str, Any]) -> Any:
        data = await self.http.call(
            "", method="POST", body={"query": query_text, "variables": variables}
        )
        if (data or {}).get("errors"):
            raise RuntimeError(
                "Linear GraphQL: " + "; ".join(str(e.get("message", "")) for e in data["errors"])
            )
        if not isinstance((data or {}).get("data"), dict):
            raise RuntimeError("Linear GraphQL returned no data")
        return data["data"]

    async def _update(self, id: str, patch: Mapping[str, Any], operation: str) -> Any:
        data = await self._graphql(
            "mutation Update($id: String!, $input: IssueUpdateInput!) { "
            "issueUpdate(id: $id, input: $input) { issue { " + DETAIL + " } } }",
            {"id": id, "input": patch},
        )
        issue = (data.get("issueUpdate") or {}).get("issue")
        if issue is None:
            raise RuntimeError(f"Linear {operation} returned no issue")
        return issue

    async def create_issue(self, input: t.CreateIssueInput) -> Any:
        body = pick(
            input,
            "teamId",
            "title",
            "description",
            "assigneeId",
            "labelIds",
            "priority",
            "projectId",
            "stateId",
        )
        data = await self._graphql(
            "mutation Create($input: IssueCreateInput!) { issueCreate(input: $input) { issue { "
            + REF
            + " } } }",
            {"input": body},
        )
        issue = (data.get("issueCreate") or {}).get("issue")
        if issue is None:
            raise RuntimeError("Linear createIssue returned no issue")
        return to_ref(issue)

    async def move_issue(self, input: t.MoveIssueInput) -> Any:
        return to_ref(
            await self._update(input["issueId"], {"stateId": input["stateId"]}, "moveIssue")
        )

    async def comment_on_issue(self, input: t.CommentInput) -> Any:
        data = await self._graphql(
            "mutation Comment($input: CommentCreateInput!) { "
            "commentCreate(input: $input) { comment { id url } } }",
            {"input": pick(input, "issueId", "body")},
        )
        comment = (data.get("commentCreate") or {}).get("comment")
        if comment is None:
            raise RuntimeError("Linear commentOnIssue returned no comment")
        return {"commentId": comment["id"], "issueId": input["issueId"], "url": comment["url"]}

    async def list_cycle_issues(self, input: t.ListCycleIssuesInput) -> Any:
        limit = nullish(input.get("limit"), 50)
        if input.get("cycleId"):
            data = await self._graphql(
                "query Cycle($id: String!, $first: Int!) { cycle(id: $id) { "
                "issues(first: $first) { nodes { " + REF + " } } } }",
                {"id": input["cycleId"], "first": limit},
            )
            cycle = data.get("cycle")
        else:
            data = await self._graphql(
                "query ActiveCycle($id: String!, $first: Int!) { team(id: $id) { "
                "activeCycle { issues(first: $first) { nodes { " + REF + " } } } } }",
                {"id": input["teamId"], "first": limit},
            )
            cycle = (data.get("team") or {}).get("activeCycle")
        return [] if cycle is None else [to_ref(r) for r in cycle["issues"]["nodes"]]

    async def link_pr(self, input: t.LinkPRInput) -> Any:
        data = await self._graphql(
            "mutation Link($issueId: String!, $url: String!, $title: String) "
            "{ attachmentLinkURL(issueId: $issueId, url: $url, title: $title) "
            "{ attachment { id url } } }",
            {"issueId": input["issueId"], "url": input["prUrl"], **pick(input, "title")},
        )
        attachment = (data.get("attachmentLinkURL") or {}).get("attachment")
        if attachment is None:
            raise RuntimeError("Linear linkPR returned no attachment")
        return {
            "issueId": input["issueId"],
            "attachmentId": attachment["id"],
            "url": attachment["url"],
        }

    async def get_issue(self, input: t.GetIssueInput) -> Any:
        data = await self._graphql(
            "query Issue($id: String!) { issue(id: $id) { " + DETAIL + " } }", {"id": input["id"]}
        )
        if data.get("issue") is None:
            raise RuntimeError(f"Linear getIssue found no issue {input['id']}")
        return to_detail(data["issue"])

    async def search_issues(self, input: t.SearchIssuesInput) -> Any:
        filters: dict[str, Any] = {}
        if "query" in input:
            filters["searchableContent"] = {"contains": input["query"]}
        for key, relation, field in (
            ("teamId", "team", "id"),
            ("state", "state", "name"),
            ("assigneeId", "assignee", "id"),
        ):
            if key in input:
                filters[relation] = {field: {"eq": input.get(key)}}
        data = await self._graphql(
            "query Issues($first: Int!, $filter: IssueFilter!) { "
            "issues(first: $first, filter: $filter) { nodes { " + DETAIL + " } } }",
            {"first": nullish(input.get("limit"), 50), "filter": filters},
        )
        return [to_detail(r) for r in data["issues"]["nodes"]]

    async def assign_issue(self, input: t.AssignIssueInput) -> Any:
        return to_detail(
            await self._update(input["issueId"], {"assigneeId": input["assigneeId"]}, "assignIssue")
        )

    async def set_priority(self, input: t.SetPriorityInput) -> Any:
        return to_detail(
            await self._update(input["issueId"], {"priority": input["priority"]}, "setPriority")
        )

    async def add_label(self, input: t.AddLabelInput) -> Any:
        data = await self._graphql(
            "query Labels($id: String!) { issue(id: $id) { labelIds } }", {"id": input["issueId"]}
        )
        if data.get("issue") is None:
            raise RuntimeError(f"Linear addLabel found no issue {input['issueId']}")
        ids = list(dict.fromkeys([*data["issue"]["labelIds"], input["labelId"]]))
        return to_detail(await self._update(input["issueId"], {"labelIds": ids}, "addLabel"))

    async def list_teams(self, input: t.ListTeamsInput) -> Any:
        data = await self._graphql(
            "query Teams($first: Int!) { teams(first: $first) { nodes { id key name } } }",
            {"first": nullish(input.get("limit"), 50)},
        )
        return [pick(r, "id", "key", "name") for r in data["teams"]["nodes"]]

    async def create_project(self, input: t.CreateProjectInput) -> Any:
        data = await self._graphql(
            "mutation Project($input: ProjectCreateInput!) { "
            "projectCreate(input: $input) { project { id name url } } }",
            {"input": pick(input, "name", "teamIds", "description")},
        )
        project = (data.get("projectCreate") or {}).get("project")
        if project is None:
            raise RuntimeError("Linear createProject returned no project")
        return pick(project, "id", "name", "url")


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(linear=Client(http))


LinearPort = Port
LinearClient = Client
LinearDeps = Deps
