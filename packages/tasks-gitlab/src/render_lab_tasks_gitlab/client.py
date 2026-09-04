"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import HttpClient, enc, js_string, nullish, pick, query, required

from . import types as t


def to_issue(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "iid": nullish(raw.get("iid"), 0),
        "title": nullish(raw.get("title"), ""),
        "state": nullish(raw.get("state"), ""),
        "webUrl": nullish(raw.get("web_url"), ""),
    }


def to_mr(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        **to_issue(raw),
        "sourceBranch": nullish(raw.get("source_branch"), ""),
        "targetBranch": nullish(raw.get("target_branch"), ""),
    }


def to_pipeline(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": nullish(raw.get("id"), 0),
        "status": nullish(raw.get("status"), ""),
        "webUrl": nullish(raw.get("web_url"), ""),
    }


class Port(Protocol):
    async def close_issue(self, input: t.CloseIssueInput) -> t.CloseIssueResult: ...
    async def comment(self, input: t.CommentInput) -> t.CommentResult: ...
    async def create_issue(self, input: t.CreateIssueInput) -> t.CreateIssueResult: ...
    async def create_merge_request(self, input: t.CreateMergeRequestInput) -> t.MergeRequest: ...
    async def get_issue(self, input: t.GetIssueInput) -> t.Issue: ...
    async def get_merge_request(self, input: t.GetMergeRequestInput) -> t.MergeRequest: ...
    async def get_pipeline_status(self, input: t.GetPipelineStatusInput) -> t.Pipeline: ...
    async def list_merge_requests(
        self, input: t.ListMergeRequestsInput
    ) -> list[t.MergeRequest]: ...
    async def merge_when_green(self, input: t.MergeWhenGreenInput) -> t.MergeResult: ...
    async def trigger_pipeline(self, input: t.TriggerPipelineInput) -> t.Pipeline: ...


@dataclass(frozen=True)
class Deps:
    gitlab: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = HttpClient(
            http,
            lambda: (self.env.get("GITLAB_URL") or "https://gitlab.com").rstrip("/") + "/api/v4",
            auth=lambda: {"PRIVATE-TOKEN": required(self.env, "GITLAB_TOKEN")},
            label="GitLab API",
        )

    def _project(self, input: Mapping[str, Any]) -> str:
        return f"/projects/{enc(input['project'])}"

    async def list_merge_requests(self, input: t.ListMergeRequestsInput) -> Any:
        params: dict[str, Any] = {}
        if "state" in input:
            params["state"] = input["state"]
        if "limit" in input:
            params["per_page"] = input["limit"]
        data = await self.http.call(
            self._project(input) + "/merge_requests" + ("?" + query(params) if params else "")
        )
        return [to_mr(r) for r in data] if isinstance(data, list) else []

    async def merge_when_green(self, input: t.MergeWhenGreenInput) -> Any:
        path = self._project(input) + f"/merge_requests/{js_string(input['iid'])}"
        data = await self.http.call(path)
        status = nullish(
            ((data or {}).get("head_pipeline") or {}).get("status"),
            ((data or {}).get("pipeline") or {}).get("status"),
        )
        if status in ("failed", "canceled"):
            raise RuntimeError(f"MR !{js_string(input['iid'])} checks failing")
        if status not in ("success", "manual"):
            raise RuntimeError(f"MR !{js_string(input['iid'])} checks pending")
        data = await self.http.call(path + "/merge", method="PUT")
        state = nullish((data or {}).get("state"), "")
        return {"iid": input["iid"], "merged": state == "merged", "state": state}

    async def create_issue(self, input: t.CreateIssueInput) -> Any:
        body = pick(input, "title", "description")
        if "labels" in input:
            body["labels"] = ",".join(input["labels"])
        data = await self.http.call(self._project(input) + "/issues", method="POST", body=body)
        return {
            "iid": nullish((data or {}).get("iid"), 0),
            "url": nullish((data or {}).get("web_url"), ""),
        }

    async def comment(self, input: t.CommentInput) -> Any:
        resource = "merge_requests" if input.get("kind") == "merge_request" else "issues"
        data = await self.http.call(
            self._project(input) + f"/{resource}/{js_string(input['iid'])}/notes",
            method="POST",
            body={"body": input["body"]},
        )
        return {"iid": input["iid"], "noteId": nullish((data or {}).get("id"), 0)}

    async def create_merge_request(self, input: t.CreateMergeRequestInput) -> Any:
        body = {
            "source_branch": input["sourceBranch"],
            "target_branch": input["targetBranch"],
            **pick(input, "title", "description"),
        }
        data = await self.http.call(
            self._project(input) + "/merge_requests", method="POST", body=body
        )
        return to_mr(data or {})

    async def get_merge_request(self, input: t.GetMergeRequestInput) -> Any:
        return to_mr(
            (
                await self.http.call(
                    self._project(input) + f"/merge_requests/{js_string(input['iid'])}"
                )
            )
            or {}
        )

    async def trigger_pipeline(self, input: t.TriggerPipelineInput) -> Any:
        return to_pipeline(
            (
                await self.http.call(
                    self._project(input) + "/pipeline", method="POST", body={"ref": input["ref"]}
                )
            )
            or {}
        )

    async def get_pipeline_status(self, input: t.GetPipelineStatusInput) -> Any:
        return to_pipeline(
            (await self.http.call(self._project(input) + f"/pipelines/{js_string(input['id'])}"))
            or {}
        )

    async def get_issue(self, input: t.GetIssueInput) -> Any:
        return to_issue(
            (await self.http.call(self._project(input) + f"/issues/{js_string(input['iid'])}"))
            or {}
        )

    async def close_issue(self, input: t.CloseIssueInput) -> Any:
        data = await self.http.call(
            self._project(input) + f"/issues/{js_string(input['iid'])}?state_event=close",
            method="PUT",
        )
        return {
            "iid": nullish((data or {}).get("iid"), input["iid"]),
            "state": nullish((data or {}).get("state"), ""),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(gitlab=Client(http))


GitLabPort = Port
GitLabClient = Client
GitLabDeps = Deps
