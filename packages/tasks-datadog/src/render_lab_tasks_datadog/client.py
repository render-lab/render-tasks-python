"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import math
import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx
from render_lab_tasks_core.http import (
    ApiError,
    HttpClient,
    enc,
    js_string,
    nullish,
    pick,
    query,
    required,
)

from . import types as t


def obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def array(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def remap(input: Mapping[str, Any], names: Mapping[str, str]) -> dict[str, Any]:
    return {v: input[k] for k, v in names.items() if k in input}


def qs(values: Mapping[str, Any]) -> str:
    return "?" + query(values) if values else ""


def validate_limit(input: Mapping[str, Any], key: str, task: str) -> None:
    if key not in input:
        return
    n = input[key]
    if not numeric(n) or not math.isfinite(n) or not 1 <= n <= 100 or int(n) != n:
        raise ValueError(f"{task} {key} must be an integer from 1 through 100.")


def monitor(value: Any) -> t.MonitorDTO:
    row = obj(value)
    try:
        id = float(nullish(row.get("id"), 0))
    except (ValueError, TypeError):
        id = 0
    if not math.isfinite(id):
        id = 0
    state = nullish(row.get("overall_state"), row.get("status"))
    if state not in ("Alert", "Warn", "No Data", "OK", "Unknown"):
        state = "Unknown"
    return {
        "id": id,
        "name": nullish(row.get("name"), ""),
        "type": nullish(row.get("type"), ""),
        "overallState": state,
        "message": nullish(row.get("message"), ""),
        "query": nullish(row.get("query"), ""),
        "tags": array(row.get("tags")),
    }


def incident_fields(input: Mapping[str, Any]) -> dict[str, Any]:
    attrs = remap(input, {"title": "title", "customerImpactScope": "customer_impact_scope"})
    fields = {
        v: {"type": "dropdown", "value": input[k]}
        for k, v in {"severity": "severity", "status": "state"}.items()
        if k in input
    }
    if fields:
        attrs["fields"] = fields
    return attrs


def incident(value: Any) -> t.IncidentDTO:
    row = obj(value)
    attrs = obj(row.get("attributes"))
    fields = obj(attrs.get("fields"))
    status = nullish(
        obj(fields.get("state")).get("value"), nullish(attrs.get("state"), attrs.get("status"))
    )
    if status not in ("active", "stable", "resolved", "unknown"):
        status = "unknown"
    return {
        "id": nullish(row.get("id"), ""),
        "title": nullish(attrs.get("title"), ""),
        "customerImpactScope": attrs.get("customer_impact_scope"),
        "severity": nullish(obj(fields.get("severity")).get("value"), attrs.get("severity")),
        "status": status,
        "createdAt": nullish(attrs.get("created"), attrs.get("created_at")),
        "modifiedAt": nullish(attrs.get("modified"), attrs.get("modified_at")),
    }


def todo_fields(input: Mapping[str, Any]) -> dict[str, Any]:
    return remap(
        input,
        {
            "content": "content",
            "completed": "completed",
            "dueDate": "due_date",
            "assignees": "assignees",
        },
    )


def todo(value: Any, incident_id: str) -> t.IncidentTodoDTO:
    row = obj(value)
    attrs = obj(row.get("attributes"))
    return {
        "id": nullish(row.get("id"), ""),
        "incidentId": incident_id,
        "content": nullish(attrs.get("content"), ""),
        "completed": attrs.get("completed") is True,
        "dueDate": attrs.get("due_date"),
        "assignees": array(attrs.get("assignees")),
    }


def downtime(value: Any) -> t.DowntimeDTO:
    row = obj(value)
    attrs = obj(row.get("attributes"))
    schedule = obj(attrs.get("schedule"))
    id = obj(attrs.get("monitor_identifier")).get("monitor_id")
    scope = attrs.get("scope")
    return {
        "id": nullish(row.get("id"), ""),
        "scope": " ".join(scope) if isinstance(scope, list) else nullish(scope, ""),
        "monitorId": id if numeric(id) else None,
        "status": nullish(attrs.get("status"), nullish(attrs.get("state"), "")),
        "start": schedule.get("start"),
        "end": schedule.get("end"),
        "message": attrs.get("message"),
    }


def timestamp(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if numeric(value) and math.isfinite(value):
        try:
            return (
                datetime.fromtimestamp(value / 1000, UTC)
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z")
            )
        except (ValueError, OverflowError, OSError):
            return None
    return None


def event(value: Any) -> t.EventDTO:
    row = obj(value)
    attrs = obj(row.get("attributes"))
    inner = obj(attrs.get("attributes"))
    return {
        "id": nullish(row.get("id"), ""),
        "title": nullish(inner.get("title"), nullish(attrs.get("title"), "")),
        "text": nullish(
            inner.get("message"), nullish(attrs.get("message"), nullish(attrs.get("text"), ""))
        ),
        "timestamp": timestamp(nullish(attrs.get("timestamp"), inner.get("timestamp"))),
        "tags": array(attrs.get("tags")),
        "url": nullish(inner.get("url"), attrs.get("url")),
        "alertType": nullish(inner.get("status"), attrs.get("status")),
    }


class Port(Protocol):
    async def await_monitor_recovery(
        self, input: t.AwaitMonitorRecoveryInput
    ) -> t.AwaitMonitorRecoveryResult: ...
    async def cancel_downtime(self, input: t.CancelDowntimeInput) -> t.CancelDowntimeResult: ...
    async def create_incident(self, input: t.CreateIncidentInput) -> t.IncidentDTO: ...
    async def create_incident_todo(self, input: t.CreateIncidentTodoInput) -> t.IncidentTodoDTO: ...
    async def get_incident(self, input: t.GetIncidentInput) -> t.IncidentDTO: ...
    async def get_monitor(self, input: t.GetMonitorInput) -> t.MonitorDTO: ...
    async def post_event(self, input: t.PostEventInput) -> t.EventDTO: ...
    async def schedule_downtime(self, input: t.ScheduleDowntimeInput) -> t.DowntimeDTO: ...
    async def search_events(self, input: t.SearchEventsInput) -> t.EventPage: ...
    async def search_monitors(self, input: t.SearchMonitorsInput) -> list[t.MonitorDTO]: ...
    async def update_incident(self, input: t.UpdateIncidentInput) -> t.IncidentDTO: ...
    async def update_incident_todo(self, input: t.UpdateIncidentTodoInput) -> t.IncidentTodoDTO: ...


@dataclass(frozen=True)
class Deps:
    datadog: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env

        def auth() -> dict[str, str]:
            return {
                "DD-API-KEY": required(self.env, "DD_API_KEY"),
                "DD-APPLICATION-KEY": required(self.env, "DD_APP_KEY"),
            }

        self.api = HttpClient(
            http,
            lambda: "https://api." + self.env.get("DD_SITE", "datadoghq.com"),
            auth=auth,
            label="Datadog API",
        )
        self.intake = HttpClient(
            http,
            lambda: "https://event-management-intake." + self.env.get("DD_SITE", "datadoghq.com"),
            auth=auth,
            label="Datadog Events API",
        )

    async def search_monitors(self, input: t.SearchMonitorsInput) -> list[t.MonitorDTO]:
        validate_limit(input, "perPage", "searchMonitors")
        data = obj(
            await self.api.call(
                "/api/v1/monitor/search"
                + qs(remap(input, {"query": "query", "page": "page", "perPage": "per_page"}))
            )
        )
        return [monitor(row) for row in array(data.get("monitors"))]

    async def get_monitor(self, input: t.GetMonitorInput) -> t.MonitorDTO:
        return monitor(await self.api.call("/api/v1/monitor/" + enc(input["monitorId"])))

    async def await_monitor_recovery(
        self, input: t.AwaitMonitorRecoveryInput
    ) -> t.AwaitMonitorRecoveryResult:
        row = await self.get_monitor(input)
        id = js_string(input["monitorId"])
        if row["overallState"] == "OK":
            return {"monitorId": input["monitorId"], "state": "OK", "recovered": True}
        if row["overallState"] == "Unknown":
            raise RuntimeError(f"Datadog monitor {id}: monitor state is unknown.")
        raise RuntimeError(f"Datadog monitor {id} still not recovered.")

    async def create_incident(self, input: t.CreateIncidentInput) -> t.IncidentDTO:
        row = obj(
            await self.api.call(
                "/api/v2/incidents",
                method="POST",
                body={"data": {"type": "incidents", "attributes": incident_fields(input)}},
            )
        )
        return incident(row.get("data"))

    async def get_incident(self, input: t.GetIncidentInput) -> t.IncidentDTO:
        row = obj(await self.api.call("/api/v2/incidents/" + enc(input["incidentId"])))
        return incident(row.get("data"))

    async def update_incident(self, input: t.UpdateIncidentInput) -> t.IncidentDTO:
        fields = incident_fields(input)
        if not fields:
            raise ValueError("updateIncident requires at least one mutable field.")
        row = obj(
            await self.api.call(
                "/api/v2/incidents/" + enc(input["incidentId"]),
                method="PATCH",
                body={
                    "data": {"id": input["incidentId"], "type": "incidents", "attributes": fields}
                },
            )
        )
        return incident(row.get("data"))

    async def create_incident_todo(self, input: t.CreateIncidentTodoInput) -> t.IncidentTodoDTO:
        row = obj(
            await self.api.call(
                "/api/v2/incidents/" + enc(input["incidentId"]) + "/relationships/todos",
                method="POST",
                body={"data": {"type": "incident_todos", "attributes": todo_fields(input)}},
            )
        )
        return todo(row.get("data"), input["incidentId"])

    async def update_incident_todo(self, input: t.UpdateIncidentTodoInput) -> t.IncidentTodoDTO:
        fields = todo_fields(input)
        if not fields:
            raise ValueError("updateIncidentTodo requires at least one mutable field.")
        row = obj(
            await self.api.call(
                "/api/v2/incidents/"
                + enc(input["incidentId"])
                + "/relationships/todos/"
                + enc(input["todoId"]),
                method="PATCH",
                body={
                    "data": {"id": input["todoId"], "type": "incident_todos", "attributes": fields}
                },
            )
        )
        return todo(row.get("data"), input["incidentId"])

    async def schedule_downtime(self, input: t.ScheduleDowntimeInput) -> t.DowntimeDTO:
        fields = remap(
            input, {"scope": "scope", "message": "message", "timezone": "display_timezone"}
        )
        if "monitorId" in input:
            fields["monitor_identifier"] = {"monitor_id": input["monitorId"]}
        schedule = pick(input, "start", "end")
        if schedule:
            fields["schedule"] = schedule
        row = obj(
            await self.api.call(
                "/api/v2/downtime",
                method="POST",
                body={"data": {"type": "downtime", "attributes": fields}},
            )
        )
        return downtime(row.get("data"))

    async def cancel_downtime(self, input: t.CancelDowntimeInput) -> t.CancelDowntimeResult:
        try:
            await self.api.call(
                "/api/v2/downtime/" + enc(input["downtimeId"]),
                method="DELETE",
                response_type="text",
            )
        except ApiError as error:
            if error.status != 404:
                raise
        return {"downtimeId": input["downtimeId"], "canceled": True}

    async def post_event(self, input: t.PostEventInput) -> t.EventDTO:
        details: dict[str, Any] = {"status": input.get("alertType", "info")}
        if "aggregationKey" in input:
            details["aggregation_key"] = input["aggregationKey"]
        attrs = {
            "title": input["title"],
            "category": "alert",
            "message": input["text"],
            "attributes": details,
            **pick(input, "tags"),
        }
        row = obj(
            await self.intake.call(
                "/api/v2/events",
                method="POST",
                body={"data": {"type": "event", "attributes": attrs}},
            )
        )
        result = event(row.get("data"))
        result["title"] = result["title"] or input["title"]
        result["text"] = result["text"] or input["text"]
        result["tags"] = result["tags"] or input.get("tags", [])
        result["alertType"] = nullish(result["alertType"], input.get("alertType"))
        return result

    async def search_events(self, input: t.SearchEventsInput) -> t.EventPage:
        validate_limit(input, "limit", "searchEvents")
        body: dict[str, Any] = {"filter": pick(input, "query", "from", "to"), "sort": "-timestamp"}
        page = pick(input, "limit", "cursor")
        if page:
            body["page"] = page
        row = obj(await self.api.call("/api/v2/events/search", method="POST", body=body))
        return {
            "events": [event(r) for r in array(row.get("data"))],
            "nextCursor": obj(obj(row.get("meta")).get("page")).get("after"),
        }


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(datadog=Client(http))


DatadogPort = Port
DatadogClient = Client
DatadogDeps = Deps
