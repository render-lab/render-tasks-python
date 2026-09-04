"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx
from render_lab_tasks_core.http import HttpClient, nullish, pick, required

from . import types as t


def to_incident(raw: Any) -> dict[str, Any]:
    raw = raw or {}
    return {
        **{k: nullish(raw.get(k), "") for k in ("id", "title", "status", "urgency")},
        "createdAt": nullish(raw.get("created_at"), ""),
        "htmlUrl": nullish(raw.get("html_url"), ""),
    }


class Port(Protocol):
    async def acknowledge(self, input: t.AckInput) -> t.EventResult: ...
    async def add_note(self, input: t.AddNoteInput) -> t.AddNoteResult: ...
    async def assign_incident(self, input: t.AssignIncidentInput) -> t.Incident: ...
    async def get_incident(self, input: t.GetIncidentInput) -> t.Incident: ...
    async def list_incidents(self, input: t.ListIncidentsInput) -> list[t.Incident]: ...
    async def list_on_call(self, input: t.ListOnCallInput) -> list[t.OnCall]: ...
    async def resolve(self, input: t.ResolveInput) -> t.EventResult: ...
    async def snooze(self, input: t.SnoozeInput) -> t.Incident: ...
    async def trigger(self, input: t.TriggerInput) -> t.EventResult: ...


@dataclass(frozen=True)
class Deps:
    pagerduty: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.events = HttpClient(http, "https://events.pagerduty.com", label="PagerDuty Events")
        self.rest = HttpClient(
            http,
            "https://api.pagerduty.com",
            auth=lambda: {
                "accept": "application/vnd.pagerduty+json;version=2",
                "authorization": "Token token=" + required(self.env, "PAGERDUTY_API_TOKEN"),
            },
            label="PagerDuty REST",
        )

    async def _enqueue(self, action: str, input: Mapping[str, Any]) -> Any:
        body: dict[str, Any] = {
            "routing_key": required(self.env, "PAGERDUTY_ROUTING_KEY"),
            "event_action": action,
        }
        if input.get("dedupKey"):
            body["dedup_key"] = input["dedupKey"]
        if action == "trigger":
            payload = {
                **pick(input, "summary", "source"),
                "severity": nullish(input.get("severity"), "error"),
            }
            if input.get("details") is not None:
                payload["custom_details"] = input["details"]
            body["payload"] = payload
        data = await self.events.call("/v2/enqueue", method="POST", body=body)
        return {
            "dedupKey": nullish((data or {}).get("dedup_key"), nullish(input.get("dedupKey"), "")),
            "status": nullish((data or {}).get("status"), ""),
        }

    async def trigger(self, input: t.TriggerInput) -> Any:
        return await self._enqueue("trigger", input)

    async def acknowledge(self, input: t.AckInput) -> Any:
        return await self._enqueue("acknowledge", input)

    async def resolve(self, input: t.ResolveInput) -> Any:
        return await self._enqueue("resolve", input)

    async def add_note(self, input: t.AddNoteInput) -> Any:
        data = await self.rest.call(
            f"/incidents/{input['incidentId']}/notes",
            method="POST",
            body={"note": {"content": input["note"]}},
        )
        return {
            "incidentId": input["incidentId"],
            "noteId": nullish(((data or {}).get("note") or {}).get("id"), ""),
        }

    async def list_incidents(self, input: t.ListIncidentsInput) -> Any:
        params: list[tuple[str, Any]] = [
            ("statuses[]", s) for s in nullish(input.get("statuses"), [])
        ]
        if "urgency" in input:
            params.append(("urgencies[]", input["urgency"]))
        if "limit" in input:
            params.append(("limit", input["limit"]))
        data = await self.rest.call("/incidents" + ("?" + urlencode(params) if params else ""))
        return [to_incident(r) for r in nullish((data or {}).get("incidents"), [])]

    async def get_incident(self, input: t.GetIncidentInput) -> Any:
        data = await self.rest.call(f"/incidents/{input['incidentId']}")
        return to_incident((data or {}).get("incident"))

    async def assign_incident(self, input: t.AssignIncidentInput) -> Any:
        data = await self.rest.call(
            f"/incidents/{input['incidentId']}",
            method="PUT",
            headers={"From": required(self.env, "PAGERDUTY_FROM_EMAIL")},
            body={
                "incident": {
                    "type": "incident_reference",
                    "assignments": [
                        {"assignee": {"id": input["assigneeId"], "type": "user_reference"}}
                    ],
                }
            },
        )
        return to_incident((data or {}).get("incident"))

    async def list_on_call(self, input: t.ListOnCallInput) -> Any:
        params: list[tuple[str, Any]] = [
            ("schedule_ids[]", s) for s in nullish(input.get("scheduleIds"), [])
        ]
        if "limit" in input:
            params.append(("limit", input["limit"]))
        data = await self.rest.call("/oncalls" + ("?" + urlencode(params) if params else ""))
        return [
            {
                "user": {k: nullish((r.get("user") or {}).get(k), "") for k in ("id", "summary")},
                "schedule": {
                    k: nullish((r.get("schedule") or {}).get(k), "") for k in ("id", "summary")
                },
                "escalationLevel": nullish(r.get("escalation_level"), 0),
            }
            for r in nullish((data or {}).get("oncalls"), [])
        ]

    async def snooze(self, input: t.SnoozeInput) -> Any:
        data = await self.rest.call(
            f"/incidents/{input['incidentId']}/snooze",
            method="POST",
            headers={"From": required(self.env, "PAGERDUTY_FROM_EMAIL")},
            body={"duration": input["duration"]},
        )
        return to_incident((data or {}).get("incident"))


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(pagerduty=Client(http))


PagerDutyPort = Port
PagerDutyClient = Client
PagerDutyDeps = Deps
