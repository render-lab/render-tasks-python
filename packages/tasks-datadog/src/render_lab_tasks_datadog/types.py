"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

type JsonValue = str | float | bool | None | list[JsonValue] | dict[str, JsonValue]

type MonitorState = (
    Literal["Alert"] | Literal["Warn"] | Literal["No Data"] | Literal["OK"] | Literal["Unknown"]
)


class MonitorDTO(TypedDict):
    id: float
    name: str
    type: str
    overallState: MonitorState
    message: str
    query: str
    tags: list[str]


class SearchMonitorsInput(TypedDict):
    query: NotRequired[str]
    page: NotRequired[float]
    perPage: NotRequired[float]


class GetMonitorInput(TypedDict):
    monitorId: float


class AwaitMonitorRecoveryInput(TypedDict):
    monitorId: float


class AwaitMonitorRecoveryResult(TypedDict):
    monitorId: float
    state: Literal["OK"]
    recovered: Literal[True]


type IncidentStatus = (
    Literal["active"] | Literal["stable"] | Literal["resolved"] | Literal["unknown"]
)


class IncidentDTO(TypedDict):
    id: str
    title: str
    customerImpactScope: str | None
    severity: str | None
    status: IncidentStatus
    createdAt: str | None
    modifiedAt: str | None


class CreateIncidentInput(TypedDict):
    title: str
    customerImpactScope: NotRequired[str]
    severity: NotRequired[str]


class GetIncidentInput(TypedDict):
    incidentId: str


class UpdateIncidentInput(TypedDict):
    incidentId: str
    title: NotRequired[str]
    customerImpactScope: NotRequired[str]
    severity: NotRequired[str]
    status: NotRequired[Literal["active", "stable", "resolved"]]


class IncidentTodoDTO(TypedDict):
    id: str
    incidentId: str
    content: str
    completed: bool
    dueDate: str | None
    assignees: list[str]


class CreateIncidentTodoInput(TypedDict):
    incidentId: str
    content: str
    dueDate: NotRequired[str]
    assignees: NotRequired[list[str]]


class UpdateIncidentTodoInput(TypedDict):
    incidentId: str
    todoId: str
    content: NotRequired[str]
    completed: NotRequired[bool]
    dueDate: NotRequired[str | None]
    assignees: NotRequired[list[str]]


class DowntimeDTO(TypedDict):
    id: str
    scope: str
    monitorId: float | None
    status: str
    start: str | None
    end: str | None
    message: str | None


class ScheduleDowntimeInput(TypedDict):
    scope: str
    monitorId: NotRequired[float]
    start: NotRequired[str]
    end: NotRequired[str]
    message: NotRequired[str]
    timezone: NotRequired[str]


class CancelDowntimeInput(TypedDict):
    downtimeId: str


class CancelDowntimeResult(TypedDict):
    downtimeId: str
    canceled: Literal[True]


class EventDTO(TypedDict):
    id: str
    title: str
    text: str
    timestamp: str | None
    tags: list[str]
    url: str | None
    alertType: str | None


class PostEventInput(TypedDict):
    title: str
    text: str
    tags: NotRequired[list[str]]
    alertType: NotRequired[str]
    aggregationKey: NotRequired[str]


SearchEventsInput = TypedDict(
    "SearchEventsInput",
    {
        "query": NotRequired[str],
        "from": NotRequired[str],
        "to": NotRequired[str],
        "limit": NotRequired[float],
        "cursor": NotRequired[str],
    },
)


class EventPage(TypedDict):
    events: list[EventDTO]
    nextCursor: str | None
