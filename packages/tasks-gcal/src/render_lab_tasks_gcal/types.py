"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class CalEvent(TypedDict):
    id: str
    summary: str
    start: str
    end: str
    htmlLink: str
    attendees: list[str]


class ListEventsInput(TypedDict):
    calendarId: NotRequired[str]
    timeMin: NotRequired[str]
    timeMax: NotRequired[str]
    limit: NotRequired[float]


class CreateEventInput(TypedDict):
    calendarId: NotRequired[str]
    summary: str
    start: str
    end: str
    description: NotRequired[str]
    attendees: NotRequired[list[str]]


class SuggestTimeInput(TypedDict):
    calendarId: NotRequired[str]
    durationMinutes: float
    withinDays: NotRequired[float]


class SuggestTimeResult(TypedDict):
    start: str
    end: str


class RespondInput(TypedDict):
    calendarId: NotRequired[str]
    eventId: str
    response: Literal["accepted"] | Literal["declined"] | Literal["tentative"]


class RespondResult(TypedDict):
    eventId: str
    response: str


class GetEventInput(TypedDict):
    calendarId: NotRequired[str]
    eventId: str


class UpdateEventInput(TypedDict):
    calendarId: NotRequired[str]
    eventId: str
    summary: NotRequired[str]
    start: NotRequired[str]
    end: NotRequired[str]
    description: NotRequired[str]
    attendees: NotRequired[list[str]]


class EventPatch(TypedDict):
    summary: NotRequired[str]
    start: NotRequired[str]
    end: NotRequired[str]
    description: NotRequired[str]
    attendees: NotRequired[list[str]]


class DeleteEventInput(TypedDict):
    calendarId: NotRequired[str]
    eventId: str


class DeleteEventResult(TypedDict):
    eventId: str
    deleted: Literal[True]


class TimeInterval(TypedDict):
    start: str
    end: str


class FindFreeBusyInput(TypedDict):
    timeMin: str
    timeMax: str
    calendarIds: NotRequired[list[str]]


class FreeBusyCalendar(TypedDict):
    calendarId: str
    busy: list[TimeInterval]


class QuickAddInput(TypedDict):
    calendarId: NotRequired[str]
    text: str
