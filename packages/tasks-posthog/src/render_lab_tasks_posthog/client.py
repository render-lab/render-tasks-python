"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import json
import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx
from render_lab_tasks_core.bounded import validate_byte_limit
from render_lab_tasks_core.http import (
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def remap(input: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, Any]:
    return {v: input[k] for k, v in names.items() if k in input}


def byte_count(value: Any) -> int:
    return len(
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    )


def event_body(input: Mapping[str, Any]) -> dict[str, Any]:
    return remap(
        input,
        {
            "event": "event",
            "distinctId": "distinct_id",
            "properties": "properties",
            "timestamp": "timestamp",
            "eventId": "uuid",
        },
    )


def rollout(value: Any) -> None:
    if value is None:
        return
    if not numeric(value) or not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError(
            f"rolloutPercentage must be between 0 and 100, received {js_string(value)}."
        )


def flag_body(input: Mapping[str, Any]) -> dict[str, Any]:
    body = pick(input, "key", "name", "active")
    if "filters" in input:
        body["filters"] = input["filters"]
    elif input.get("rolloutPercentage") is not None:
        body["filters"] = {
            "groups": [{"properties": [], "rollout_percentage": input["rolloutPercentage"]}]
        }
    return body


def flag(value: Any) -> t.FeatureFlagDTO:
    row = obj(value)
    filters = obj(row.get("filters"))
    groups = filters.get("groups")
    group = obj(groups[0]) if isinstance(groups, list) and groups else {}
    percent = (
        row.get("rollout_percentage")
        if numeric(row.get("rollout_percentage"))
        else group.get("rollout_percentage")
    )
    return {
        "id": row["id"] if numeric(row.get("id")) else 0,
        "key": nullish(row.get("key"), ""),
        "name": nullish(row.get("name"), ""),
        "active": nullish(row.get("active"), False),
        "filters": filters,
        "rolloutPercentage": percent if numeric(percent) else None,
    }


def export_status(row: Mapping[str, Any]) -> Literal["failed", "completed", "running"]:
    return (
        "failed"
        if row.get("exception")
        else "completed"
        if row.get("has_content") is True
        else "running"
    )


class Port(Protocol):
    async def await_export(self, input: t.AwaitExportInput) -> t.ExportResultDTO: ...
    async def await_query(self, input: t.AwaitQueryInput) -> t.QueryResultDTO: ...
    async def capture(self, input: t.CaptureInput) -> t.IngestionResult: ...
    async def capture_batch(self, input: t.CaptureBatchInput) -> t.IngestionResult: ...
    async def create_annotation(self, input: t.CreateAnnotationInput) -> t.AnnotationDTO: ...
    async def create_export(self, input: t.CreateExportInput) -> t.ExportRunDTO: ...
    async def create_feature_flag(self, input: t.CreateFeatureFlagInput) -> t.FeatureFlagDTO: ...
    async def evaluate_flags(self, input: t.EvaluateFlagsInput) -> t.EvaluateFlagsResult: ...
    async def group_identify(self, input: t.GroupIdentifyInput) -> t.IngestionResult: ...
    async def identify(self, input: t.IdentifyInput) -> t.IngestionResult: ...
    async def run_query(self, input: t.RunQueryInput) -> t.QueryRunDTO: ...
    async def update_feature_flag(self, input: t.UpdateFeatureFlagInput) -> t.FeatureFlagDTO: ...


@dataclass(frozen=True)
class Deps:
    posthog: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.http = http
        self.api = HttpClient(http, self._host, label="PostHog API")

    def _host(self) -> str:
        return self.env.get("POSTHOG_HOST", "https://us.posthog.com").rstrip("/")

    def _path(self, suffix: str) -> str:
        return "/api/projects/" + enc(required(self.env, "POSTHOG_PROJECT_ID")) + suffix

    def _auth(self) -> dict[str, str]:
        return {"authorization": "Bearer " + required(self.env, "POSTHOG_PERSONAL_API_KEY")}

    async def _ingest(self, body: Mapping[str, Any], path: str = "/capture/") -> None:
        await self.api.call(
            path,
            method="POST",
            body={"api_key": required(self.env, "POSTHOG_PROJECT_API_KEY"), **body},
        )

    async def capture(self, input: t.CaptureInput) -> t.IngestionResult:
        await self._ingest(event_body(input))
        return {"accepted": True, "eventCount": 1}

    async def capture_batch(self, input: t.CaptureBatchInput) -> t.IngestionResult:
        n = len(input["events"])
        if not 1 <= n <= 500:
            raise ValueError(f"captureBatch accepts 1..500 events, received {n}.")
        size = byte_count(input["events"])
        if size > 3500000:
            raise ValueError(
                f"captureBatch serialized body is {size} bytes, above the "
                f"limit of 3500000. Send fewer events per batch."
            )
        await self._ingest({"batch": [event_body(e) for e in input["events"]]}, "/batch/")
        return {"accepted": True, "eventCount": n}

    async def identify(self, input: t.IdentifyInput) -> t.IngestionResult:
        await self._ingest(
            {
                "event": "$identify",
                "distinct_id": input["distinctId"],
                "properties": remap(
                    input, {"properties": "$set", "propertiesSetOnce": "$set_once"}
                ),
                **remap(input, {"eventId": "uuid"}),
            }
        )
        return {"accepted": True, "eventCount": 1}

    async def group_identify(self, input: t.GroupIdentifyInput) -> t.IngestionResult:
        await self._ingest(
            {
                "event": "$groupidentify",
                "distinct_id": input["groupKey"],
                "properties": {
                    "$group_type": input["groupType"],
                    "$group_key": input["groupKey"],
                    "$group_set": input["properties"],
                },
                **remap(input, {"eventId": "uuid"}),
            }
        )
        return {"accepted": True, "eventCount": 1}

    async def evaluate_flags(self, input: t.EvaluateFlagsInput) -> t.EvaluateFlagsResult:
        row = obj(
            await self.api.call(
                "/flags/?v=2",
                method="POST",
                body={
                    "api_key": required(self.env, "POSTHOG_PROJECT_API_KEY"),
                    **remap(
                        input,
                        {
                            "distinctId": "distinct_id",
                            "groups": "groups",
                            "personProperties": "person_properties",
                            "groupProperties": "group_properties",
                        },
                    ),
                },
            )
        )
        flags: list[t.FlagEvaluationDTO] = []
        for key, value in obj(row.get("flags")).items():
            value = obj(value)
            reason = value.get("reason")
            flags.append(
                {
                    "key": key,
                    "enabled": nullish(value.get("enabled"), False),
                    "variant": value.get("variant")
                    if isinstance(value.get("variant"), (str, bool))
                    else None,
                    "reason": reason
                    if isinstance(reason, str)
                    else nullish(obj(reason).get("description"), obj(reason).get("code")),
                }
            )
        return {"flags": flags}

    async def create_feature_flag(self, input: t.CreateFeatureFlagInput) -> t.FeatureFlagDTO:
        rollout(input.get("rolloutPercentage"))
        return flag(
            await self.api.call(
                self._path("/feature_flags/"),
                method="POST",
                headers=self._auth(),
                body=flag_body(input),
            )
        )

    async def update_feature_flag(self, input: t.UpdateFeatureFlagInput) -> t.FeatureFlagDTO:
        if not any(k in input for k in ("name", "active", "filters", "rolloutPercentage")):
            raise ValueError(
                "updateFeatureFlag requires at least one of name, "
                "active, filters, or rolloutPercentage."
            )
        rollout(input.get("rolloutPercentage"))
        return flag(
            await self.api.call(
                self._path("/feature_flags/" + enc(input["flagId"]) + "/"),
                method="PATCH",
                headers=self._auth(),
                body=flag_body(input),
            )
        )

    async def run_query(self, input: t.RunQueryInput) -> t.QueryRunDTO:
        if not input["clientQueryId"].strip():
            raise ValueError("runQuery requires a nonempty clientQueryId.")
        row = obj(
            await self.api.call(
                self._path("/query/"),
                method="POST",
                headers=self._auth(),
                body={
                    "query": input["query"],
                    "client_query_id": input["clientQueryId"],
                    "refresh": "force_async",
                    **pick(input, "name"),
                },
            )
        )
        status = obj(nullish(row.get("query_status"), row))
        return {
            "queryId": nullish(status.get("id"), input["clientQueryId"]),
            "complete": status.get("complete") is True,
            "error": status.get("error") is True,
            "errorMessage": status.get("error_message"),
        }

    async def await_query(self, input: t.AwaitQueryInput) -> t.QueryResultDTO:
        limit = validate_byte_limit(input.get("maxResultBytes", 1000000), 3500000)
        row = obj(
            await self.api.call(
                self._path("/query/" + enc(input["queryId"]) + "/"), headers=self._auth()
            )
        )
        status = obj(nullish(row.get("query_status"), row))
        if status.get("error") is True:
            raise RuntimeError(
                f"PostHog query {input['queryId']} failed: "
                f"{nullish(status.get('error_message'), 'unknown error')}."
            )
        if status.get("complete") is not True:
            raise RuntimeError(f"PostHog query {input['queryId']} is still running.")
        result = status.get("results")
        size = byte_count(result)
        if size > limit:
            raise ValueError(
                f"PostHog query {input['queryId']} result is {size} "
                f"bytes, which exceeds maxResultBytes of {limit}. Narrow "
                f"the query or request fewer rows."
            )
        return {
            "queryId": input["queryId"],
            "complete": True,
            "error": False,
            "errorMessage": None,
            "results": result,
            "byteCount": size,
        }

    async def create_export(self, input: t.CreateExportInput) -> t.ExportRunDTO:
        if sum(k in input for k in ("insightId", "dashboardId", "query")) != 1:
            raise ValueError(
                "createExport requires exactly one of insightId, dashboardId, or query."
            )
        body = remap(
            input,
            {"exportFormat": "export_format", "insightId": "insight", "dashboardId": "dashboard"},
        )
        if "query" in input:
            body["export_context"] = {"source": input["query"]}
        row = obj(
            await self.api.call(
                self._path("/exports/"), method="POST", headers=self._auth(), body=body
            )
        )
        return {"exportId": js_string(nullish(row.get("id"), "")), "status": export_status(row)}

    async def await_export(self, input: t.AwaitExportInput) -> t.ExportResultDTO:
        id = input["exportId"]
        row = obj(
            await self.api.call(self._path("/exports/" + enc(id) + "/"), headers=self._auth())
        )
        status = export_status(row)
        if status == "failed":
            raise RuntimeError(f"PostHog export {id} failed.")
        if status != "completed":
            raise RuntimeError(f"PostHog export {id} is still {status}.")
        async with self.http.stream(
            "GET",
            self._host() + self._path("/exports/" + enc(id) + "/content/"),
            headers=self._auth(),
            follow_redirects=False,
        ) as response:
            url = response.headers.get("location")
            if not 300 <= response.status_code < 400 or not url:
                raise RuntimeError(
                    f"PostHog export {id} content did not redirect to a "
                    f"download URL (status {response.status_code})."
                )
        return {"exportId": id, "status": "completed", "downloadUrl": url}

    async def create_annotation(self, input: t.CreateAnnotationInput) -> t.AnnotationDTO:
        row = obj(
            await self.api.call(
                self._path("/annotations/"),
                method="POST",
                headers=self._auth(),
                body=remap(
                    input,
                    {
                        "content": "content",
                        "dateMarker": "date_marker",
                        "scope": "scope",
                        "dashboardItemId": "dashboard_item",
                    },
                ),
            )
        )
        return {
            "id": row["id"] if numeric(row.get("id")) else 0,
            "content": nullish(row.get("content"), input["content"]),
            "dateMarker": nullish(row.get("date_marker"), ""),
            "scope": nullish(row.get("scope"), input.get("scope", "project")),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(posthog=Client(http))


PosthogPort = Port
PosthogClient = Client
PosthogDeps = Deps
