"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import base64
import json
import math
import os
import uuid
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, enc, nullish, pick, required

from . import types as t


def js_string(raw: Mapping[str, Any], key: str) -> str:
    if key not in raw:
        return "undefined"
    if raw[key] is None:
        return "null"
    return str(raw[key])


def text_to_adf(text: str) -> dict[str, Any]:
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": line}] if line else []}
            for line in text.split("\n")
        ],
    }


def to_issue(raw: Any, base: str) -> dict[str, Any]:
    raw = raw or {}
    key = js_string(raw, "key")
    fields = raw.get("fields") or {}
    return {
        "key": key,
        "summary": nullish(fields.get("summary"), ""),
        "status": nullish((fields.get("status") or {}).get("name"), ""),
        "assignee": (fields.get("assignee") or {}).get("displayName"),
        "issueType": nullish((fields.get("issuetype") or {}).get("name"), ""),
        "url": base + "/browse/" + key,
    }


class Port(Protocol):
    async def add_attachment(self, input: t.AddAttachmentInput) -> t.AddAttachmentResult: ...
    async def assign_issue(self, input: t.AssignIssueInput) -> t.AssignIssueResult: ...
    async def comment(self, input: t.CommentInput) -> t.CommentResult: ...
    async def create_issue(self, input: t.CreateIssueInput) -> t.CreateIssueResult: ...
    async def get_issue(self, input: t.GetIssueInput) -> t.JiraIssueDetail: ...
    async def jql(self, input: t.JqlInput) -> list[t.JiraIssue]: ...
    async def link_issues(self, input: t.LinkIssuesInput) -> t.LinkIssuesResult: ...
    async def list_transitions(self, input: t.ListTransitionsInput) -> list[t.JiraTransition]: ...
    async def transition(self, input: t.TransitionInput) -> t.TransitionResult: ...
    async def update_issue(self, input: t.UpdateIssueInput) -> t.UpdateIssueResult: ...


@dataclass(frozen=True)
class Deps:
    jira: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http, lambda: self.base_url() + "/rest/api/3", auth=self._auth, label="Jira API"
        )

    def base_url(self) -> str:
        return required(self.env, "JIRA_BASE_URL").rstrip("/")

    def _auth(self) -> dict[str, str]:
        raw = required(self.env, "JIRA_EMAIL") + ":" + required(self.env, "JIRA_API_TOKEN")
        return {
            "authorization": "Basic " + base64.b64encode(raw.encode()).decode(),
            "accept": "application/json",
        }

    async def _json(self, path: str, **kwargs: Any) -> Any:
        text = await self.http.call(path, response_type="text", **kwargs)
        return json.loads(text) if text else {}

    async def create_issue(self, input: t.CreateIssueInput) -> Any:
        fields: dict[str, Any] = {
            "project": {"key": input["projectKey"]},
            "summary": input["summary"],
            "issuetype": {"name": nullish(input.get("issueType"), "Task")},
        }
        if input.get("labels") is not None:
            fields["labels"] = input["labels"]
        if input.get("description"):
            fields["description"] = text_to_adf(input["description"])
        data = await self._json("/issue", method="POST", body={"fields": fields})
        id = js_string(data, "id")
        key = js_string(data, "key")
        return {"id": id, "key": key, "url": self.base_url() + "/browse/" + key}

    async def transition(self, input: t.TransitionInput) -> Any:
        path = f"/issue/{enc(input['issueKey'])}/transitions"
        data = await self._json(path)
        match = next(
            (
                r
                for r in nullish(data.get("transitions"), [])
                if r["id"] == input["to"] or r["name"].lower() == input["to"].lower()
            ),
            None,
        )
        await self.http.call(
            path,
            method="POST",
            body={"transition": {"id": match["id"] if match is not None else input["to"]}},
            response_type="text",
        )
        return pick(input, "issueKey", "to")

    async def comment(self, input: t.CommentInput) -> Any:
        data = await self._json(
            f"/issue/{enc(input['issueKey'])}/comment",
            method="POST",
            body={"body": text_to_adf(input["body"])},
        )
        return {"issueKey": input["issueKey"], "commentId": js_string(data, "id")}

    async def jql(self, input: t.JqlInput) -> Any:
        limit = nullish(input.get("limit"), 50)
        if (
            isinstance(limit, bool)
            or not isinstance(limit, (int, float))
            or not math.isfinite(limit)
            or limit < 0
            or int(limit) != limit
        ):
            raise ValueError("limit must be a non-negative integer")
        if limit == 0:
            return []
        data = await self._json(
            "/search/jql",
            method="POST",
            body={
                "jql": input["jql"],
                "maxResults": int(limit),
                "fields": ["summary", "status"],
            },
        )
        return [
            pick(to_issue(r, self.base_url()), "key", "summary", "status", "url")
            for r in nullish(data.get("issues"), [])
        ]

    async def get_issue(self, input: t.GetIssueInput) -> Any:
        return to_issue(await self._json(f"/issue/{enc(input['issueKey'])}"), self.base_url())

    async def update_issue(self, input: t.UpdateIssueInput) -> Any:
        await self.http.call(
            f"/issue/{enc(input['issueKey'])}",
            method="PUT",
            body={"fields": input["fields"]},
            response_type="text",
        )
        return {"key": input["issueKey"], "updated": True}

    async def assign_issue(self, input: t.AssignIssueInput) -> Any:
        await self.http.call(
            f"/issue/{enc(input['issueKey'])}/assignee",
            method="PUT",
            body={"accountId": input["accountId"]},
            response_type="text",
        )
        return {"key": input["issueKey"], "assigned": True}

    async def list_transitions(self, input: t.ListTransitionsInput) -> Any:
        data = await self._json(f"/issue/{enc(input['issueKey'])}/transitions")
        return [
            {
                "id": js_string(r, "id"),
                "name": js_string(r, "name"),
                "toStatus": nullish((r.get("to") or {}).get("name"), ""),
            }
            for r in nullish(data.get("transitions"), [])
        ]

    async def link_issues(self, input: t.LinkIssuesInput) -> Any:
        await self.http.call(
            "/issueLink",
            method="POST",
            body={
                "type": {"name": input["type"]},
                "inwardIssue": {"key": input["inwardIssue"]},
                "outwardIssue": {"key": input["outwardIssue"]},
            },
            response_type="text",
        )
        return {"linked": True}

    async def add_attachment(self, input: t.AddAttachmentInput) -> Any:
        filename = input["filename"]
        if any(c in filename for c in ("\r", "\n", '"')):
            raise ValueError("filename must not contain CR, LF, or quotes")
        boundary = "----renderTasksJira" + uuid.uuid4().hex
        raw = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
            + input["content"]
            + f"\r\n--{boundary}--\r\n"
        )
        data = await self.http.call(
            f"/issue/{enc(input['issueKey'])}/attachments",
            method="POST",
            raw_body=raw,
            headers={
                "content-type": f"multipart/form-data; boundary={boundary}",
                "X-Atlassian-Token": "no-check",
            },
        )
        first = (data[0] if data else {}) if isinstance(data, list) else data or {}
        return {"id": js_string(first, "id"), "filename": js_string(first, "filename")}


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(jira=Client(http))


JiraPort = Port
JiraClient = Client
JiraDeps = Deps
