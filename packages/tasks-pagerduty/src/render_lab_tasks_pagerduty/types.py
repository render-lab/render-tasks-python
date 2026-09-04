"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict


class OnCallSchedule(TypedDict):
    id: str
    summary: str


class OnCallUser(TypedDict):
    id: str
    summary: str


type Severity = Literal["critical"] | Literal["error"] | Literal["warning"] | Literal["info"]


class TriggerInput(TypedDict):
    summary: str
    source: str
    severity: NotRequired[Severity]
    dedupKey: NotRequired[str]
    details: NotRequired[dict[str, str]]


class EventResult(TypedDict):
    dedupKey: str
    status: str


class AckInput(TypedDict):
    dedupKey: str


class ResolveInput(TypedDict):
    dedupKey: str


class AddNoteInput(TypedDict):
    incidentId: str
    note: str


class AddNoteResult(TypedDict):
    incidentId: str
    noteId: str


type IncidentStatus = Literal["triggered"] | Literal["acknowledged"] | Literal["resolved"]

type Urgency = Literal["high"] | Literal["low"]


class Incident(TypedDict):
    id: str
    title: str
    status: str
    urgency: str
    createdAt: str
    htmlUrl: str


class ListIncidentsInput(TypedDict):
    statuses: NotRequired[list[IncidentStatus]]
    urgency: NotRequired[Urgency]
    limit: NotRequired[float]


class GetIncidentInput(TypedDict):
    incidentId: str


class AssignIncidentInput(TypedDict):
    incidentId: str
    assigneeId: str


class OnCall(TypedDict):
    user: OnCallUser
    schedule: OnCallSchedule
    escalationLevel: float


class ListOnCallInput(TypedDict):
    scheduleIds: NotRequired[list[str]]
    limit: NotRequired[float]


class SnoozeInput(TypedDict):
    incidentId: str
    duration: float
