"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, js_string, nullish, pick, query, required

from . import types as t


def to_issue(raw: Any) -> dict[str, Any]:
    count = nullish(raw.get("count"), 0)
    if isinstance(count, str):
        try:
            count = float(count.strip()) if count.strip() else 0
        except ValueError:
            count = None
        if isinstance(count, float) and not math.isfinite(count):
            count = None
    return {
        **{
            k: nullish(raw.get(k), "")
            for k in (
                "id",
                "shortId",
                "title",
                "culprit",
                "level",
                "permalink",
                "firstSeen",
                "lastSeen",
                "status",
            )
        },
        "count": count,
    }


def to_event(raw: Any) -> dict[str, Any]:
    tags = {
        tag["key"]: nullish(tag.get("value"), "")
        for tag in nullish(raw.get("tags"), [])
        if tag.get("key")
    }
    frames = []
    for entry in nullish(raw.get("entries"), []):
        if entry.get("type") != "exception":
            continue
        for value in nullish((entry.get("data") or {}).get("values"), []):
            for frame in nullish((value.get("stacktrace") or {}).get("frames"), []):
                loc = nullish(frame.get("filename"), nullish(frame.get("module"), "?"))
                line = (":" + js_string(frame["lineNo"])) if "lineNo" in frame else ""
                frames.append(f"{loc}{line} in {nullish(frame.get('function'), '?')}")
    return {
        **{
            k: nullish(raw.get(k), "") for k in ("id", "message", "title", "dateCreated", "culprit")
        },
        "eventId": nullish(raw.get("eventID"), ""),
        "stacktrace": "\n".join(frames),
        "tags": tags,
    }


class Port(Protocol):
    async def add_comment(self, input: t.AddCommentInput) -> t.CommentResult: ...
    async def assign_issue(self, input: t.AssignIssueInput) -> t.AssignResult: ...
    async def get_issue(self, input: t.GetIssueInput) -> t.SentryIssue: ...
    async def get_latest_event(self, input: t.GetLatestEventInput) -> t.SentryEvent: ...
    async def ignore_issue(self, input: t.IgnoreIssueInput) -> t.SentryIssue: ...
    async def list_events(self, input: t.ListEventsInput) -> list[t.SentryEvent]: ...
    async def list_new_errors(self, input: t.ListNewErrorsInput) -> list[t.SentryIssue]: ...
    async def list_projects(self, input: t.ListProjectsInput) -> list[t.SentryProject]: ...
    async def resolve_issue(self, input: t.ResolveIssueInput) -> t.ResolveResult: ...


@dataclass(frozen=True)
class Deps:
    sentry: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            lambda: "https://" + (self.env.get("SENTRY_HOST") or "sentry.io") + "/api/0",
            auth=lambda: {"authorization": "Bearer " + required(self.env, "SENTRY_AUTH_TOKEN")},
            label="Sentry API",
        )

    async def list_new_errors(self, input: t.ListNewErrorsInput) -> Any:
        params = query(pick(input, "query", "limit"))
        data = await self.http.call(
            f"/projects/{required(self.env, 'SENTRY_ORG')}/{input['project']}/issues/"
            + ("?" + params if params else "")
        )
        return [to_issue(r) for r in data] if isinstance(data, list) else []

    async def get_issue(self, input: t.GetIssueInput) -> Any:
        return to_issue(await self.http.call(f"/issues/{input['issueId']}/"))

    async def resolve_issue(self, input: t.ResolveIssueInput) -> Any:
        data = await self.http.call(
            f"/issues/{input['issueId']}/", method="PUT", body={"status": "resolved"}
        )
        return {"issueId": input["issueId"], "status": to_issue(data)["status"]}

    async def assign_issue(self, input: t.AssignIssueInput) -> Any:
        await self.http.call(
            f"/issues/{input['issueId']}/", method="PUT", body={"assignedTo": input["assignee"]}
        )
        return pick(input, "issueId", "assignee")

    async def ignore_issue(self, input: t.IgnoreIssueInput) -> Any:
        return to_issue(
            await self.http.call(
                f"/issues/{input['issueId']}/", method="PUT", body={"status": "ignored"}
            )
        )

    async def get_latest_event(self, input: t.GetLatestEventInput) -> Any:
        return to_event(await self.http.call(f"/issues/{input['issueId']}/events/latest/"))

    async def list_events(self, input: t.ListEventsInput) -> Any:
        params = query(pick(input, "limit"))
        data = await self.http.call(
            f"/issues/{input['issueId']}/events/" + ("?" + params if params else "")
        )
        return [to_event(r) for r in data] if isinstance(data, list) else []

    async def add_comment(self, input: t.AddCommentInput) -> Any:
        data = await self.http.call(
            f"/issues/{input['issueId']}/comments/", method="POST", body={"text": input["text"]}
        )
        return {"id": str(nullish((data or {}).get("id"), ""))}

    async def list_projects(self, input: t.ListProjectsInput) -> Any:
        data = await self.http.call(f"/organizations/{required(self.env, 'SENTRY_ORG')}/projects/")
        return (
            [{k: nullish(r.get(k), "") for k in ("id", "slug", "name")} for r in data]
            if isinstance(data, list)
            else []
        )


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(sentry=Client(http))


SentryPort = Port
SentryClient = Client
SentryDeps = Deps
