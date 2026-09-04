"""Injected vendor interface and one-attempt async HTTP adapter."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol, cast

import httpx
from render_lab_tasks_core.google_auth import GoogleAccessToken
from render_lab_tasks_core.http import HttpClient, enc, nullish, pick, query

from . import types as t


def iso(value: datetime) -> str:
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_date(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def event(row: Any) -> t.CalEvent:
    return {
        "id": row.get("id", ""),
        "summary": nullish(row.get("summary"), ""),
        "start": row.get("start", {}).get("dateTime", row.get("start", {}).get("date", "")),
        "end": row.get("end", {}).get("dateTime", row.get("end", {}).get("date", "")),
        "htmlLink": nullish(row.get("htmlLink"), ""),
        "attendees": [a["email"] for a in row.get("attendees", []) if a.get("email")],
    }


def event_body(input: Mapping[str, Any]) -> dict[str, Any]:
    body = pick(input, "summary", "description")
    for key in ("start", "end"):
        if key in input:
            body[key] = {"dateTime": input[key]}
    if "attendees" in input:
        body["attendees"] = [{"email": address} for address in input["attendees"]]
    return body


class Port(Protocol):
    async def create_event(self, input: t.CreateEventInput) -> t.CalEvent: ...
    async def delete_event(self, input: t.DeleteEventInput) -> t.DeleteEventResult: ...
    async def find_free_busy(self, input: t.FindFreeBusyInput) -> list[t.FreeBusyCalendar]: ...
    async def get_event(self, input: t.GetEventInput) -> t.CalEvent: ...
    async def list_events(self, input: t.ListEventsInput) -> list[t.CalEvent]: ...
    async def quick_add(self, input: t.QuickAddInput) -> t.CalEvent: ...
    async def respond(self, input: t.RespondInput) -> t.RespondResult: ...
    async def suggest_time(self, input: t.SuggestTimeInput) -> t.SuggestTimeResult: ...
    async def update_event(self, input: t.UpdateEventInput) -> t.CalEvent: ...


@dataclass(frozen=True)
class Deps:
    gcal: Port


class Client:
    def __init__(self, http: httpx.AsyncClient, env: Mapping[str, str] | None = None) -> None:
        self.env = os.environ if env is None else env
        self.auth = GoogleAccessToken(http, self.env)
        self.api = HttpClient(
            http,
            "https://www.googleapis.com/calendar/v3",
            auth=self.auth.headers,
            label="Google Calendar",
        )
        self.now: Callable[[], datetime] = lambda: datetime.now(UTC)

    def _calendar(self, input: Mapping[str, Any]) -> str:
        return "/calendars/" + enc(
            input.get("calendarId", self.env.get("GCAL_CALENDAR_ID", "primary"))
        )

    async def list_events(self, input: t.ListEventsInput) -> list[t.CalEvent]:
        params: dict[str, Any] = {"singleEvents": "true", "orderBy": "startTime"}
        params.update(pick(input, "timeMin", "timeMax"))
        if "limit" in input:
            params["maxResults"] = input["limit"]
        data = await self.api.call(self._calendar(input) + "/events?" + query(params))
        return [event(row) for row in data.get("items", [])]

    async def get_event(self, input: t.GetEventInput) -> t.CalEvent:
        return event(
            await self.api.call(self._calendar(input) + "/events/" + enc(input["eventId"]))
        )

    async def create_event(self, input: t.CreateEventInput) -> t.CalEvent:
        body = event_body(input)
        body.setdefault("attendees", [])
        return event(
            await self.api.call(self._calendar(input) + "/events", method="POST", body=body)
        )

    async def update_event(self, input: t.UpdateEventInput) -> t.CalEvent:
        return event(
            await self.api.call(
                self._calendar(input) + "/events/" + enc(input["eventId"]),
                method="PATCH",
                body=event_body(input),
            )
        )

    async def delete_event(self, input: t.DeleteEventInput) -> t.DeleteEventResult:
        await self.api.call(
            self._calendar(input) + "/events/" + enc(input["eventId"]),
            method="DELETE",
            response_type="text",
        )
        return {"eventId": input["eventId"], "deleted": True}

    async def respond(self, input: t.RespondInput) -> t.RespondResult:
        await self.api.call(
            self._calendar(input) + "/events/" + enc(input["eventId"]) + "?sendUpdates=all",
            method="PATCH",
            body={"attendees": [{"self": True, "responseStatus": input["response"]}]},
        )
        return {"eventId": input["eventId"], "response": input["response"]}

    async def quick_add(self, input: t.QuickAddInput) -> t.CalEvent:
        return event(
            await self.api.call(
                self._calendar(input) + "/events/quickAdd?" + query({"text": input["text"]}),
                method="POST",
            )
        )

    async def find_free_busy(self, input: t.FindFreeBusyInput) -> list[t.FreeBusyCalendar]:
        ids = input.get("calendarIds") or [self.env.get("GCAL_CALENDAR_ID", "primary")]
        data = await self.api.call(
            "/freeBusy",
            method="POST",
            body={
                "timeMin": input["timeMin"],
                "timeMax": input["timeMax"],
                "items": [{"id": id} for id in ids],
            },
        )
        return [
            {
                "calendarId": id,
                "busy": [
                    {"start": nullish(b.get("start"), ""), "end": nullish(b.get("end"), "")}
                    for b in cal.get("busy", [])
                ],
            }
            for id, cal in data.get("calendars", {}).items()
        ]

    async def suggest_time(self, input: t.SuggestTimeInput) -> t.SuggestTimeResult:
        start = self.now()
        until = start + timedelta(days=input.get("withinDays", 7))
        events = await self.list_events(
            cast(
                t.ListEventsInput,
                {
                    **pick(input, "calendarId"),
                    "timeMin": iso(start),
                    "timeMax": iso(until),
                    "limit": 250,
                },
            )
        )
        duration = timedelta(minutes=input["durationMinutes"])
        cursor = start
        for row in sorted(events, key=lambda e: parse_date(e["start"])):
            left, right = parse_date(row["start"]), parse_date(row["end"])
            if right <= cursor or left >= until:
                continue
            if left - cursor >= duration:
                return {"start": iso(cursor), "end": iso(cursor + duration)}
            cursor = max(cursor, right)
        if cursor + duration <= until:
            return {"start": iso(cursor), "end": iso(cursor + duration)}
        raise RuntimeError("No free slot found in the requested window")


@asynccontextmanager
async def dependencies(deps: Deps | None) -> AsyncIterator[Deps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield Deps(gcal=Client(http))


GcalPort = Port
GcalClient = Client
GcalDeps = Deps
