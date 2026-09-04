"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Any, Literal, NotRequired, TypedDict

from render_lab_tasks_core.bounded import BoundedBinary, BoundedText


class UploadFilesResultFilesItem(TypedDict):
    name: str
    contentType: str
    byteCount: float


class BrowserActionValueVariant7(TypedDict):
    type: Literal["extractText"]
    selector: str
    maxBytes: NotRequired[float]


class BrowserActionValueVariant6(TypedDict):
    type: Literal["waitForSelector"]
    selector: str
    state: NotRequired[
        Literal["attached"] | Literal["detached"] | Literal["visible"] | Literal["hidden"]
    ]


class BrowserActionValueVariant5(TypedDict):
    type: Literal["select"]
    selector: str
    value: str


class BrowserActionValueVariant4(TypedDict):
    type: Literal["press"]
    selector: NotRequired[str]
    key: str


class BrowserActionValueVariant3(TypedDict):
    type: Literal["fill"]
    selector: str
    value: str


class BrowserActionValueVariant2(TypedDict):
    type: Literal["click"]
    selector: str


class BrowserActionValueVariant1(TypedDict):
    type: Literal["goto"]
    url: str
    waitUntil: NotRequired[Literal["load"] | Literal["domcontentloaded"] | Literal["networkidle"]]


class CreateSessionInputViewport(TypedDict):
    width: float
    height: float


type SessionStatus = (
    Literal["PENDING"]
    | Literal["RUNNING"]
    | Literal["ERROR"]
    | Literal["TIMED_OUT"]
    | Literal["COMPLETED"]
)

type BrowserbaseRegion = (
    Literal["us-west-2"]
    | Literal["us-east-1"]
    | Literal["eu-central-1"]
    | Literal["ap-southeast-1"]
)


class ContextDTO(TypedDict):
    contextId: str
    projectId: str
    createdAt: str
    updatedAt: str


class CreateContextInput(TypedDict):
    projectId: NotRequired[str]


class CreateContextResult(TypedDict):
    contextId: str


class DeleteContextInput(TypedDict):
    contextId: str


class DeleteContextResult(TypedDict):
    contextId: str
    deleted: bool


class SessionDTO(TypedDict):
    sessionId: str
    projectId: str
    status: SessionStatus
    contextId: str | None
    region: BrowserbaseRegion
    keepAlive: bool
    createdAt: str
    updatedAt: str
    startedAt: str
    expiresAt: str


class CreateSessionInput(TypedDict):
    idempotencyKey: str
    projectId: NotRequired[str]
    contextId: NotRequired[str]
    persistContext: NotRequired[bool]
    region: NotRequired[BrowserbaseRegion]
    keepAlive: NotRequired[bool]
    timeoutSeconds: NotRequired[float]
    proxies: NotRequired[bool]
    blockAds: NotRequired[bool]
    solveCaptchas: NotRequired[bool]
    recordSession: NotRequired[bool]
    logSession: NotRequired[bool]
    viewport: NotRequired[CreateSessionInputViewport]
    allowedDomains: NotRequired[list[str]]
    userMetadata: NotRequired[dict[str, str]]


class CreateSessionResult(SessionDTO):
    created: bool


class SessionIdInput(TypedDict):
    sessionId: str


class CloseSessionResult(TypedDict):
    sessionId: str
    status: SessionStatus
    changed: bool


type BrowserAction = (
    BrowserActionValueVariant1
    | BrowserActionValueVariant2
    | BrowserActionValueVariant3
    | BrowserActionValueVariant4
    | BrowserActionValueVariant5
    | BrowserActionValueVariant6
    | BrowserActionValueVariant7
)


class RunActionsInput(SessionIdInput):
    actions: list[BrowserAction]
    actionTimeoutMs: NotRequired[float]


class ActionResultDTO(TypedDict):
    index: float
    type: Literal["goto", "click", "fill", "press", "select", "waitForSelector", "extractText"]
    url: str
    title: str
    text: BoundedText | None


class RunActionsResult(TypedDict):
    sessionId: str
    actions: list[ActionResultDTO]


class CaptureScreenshotInput(SessionIdInput):
    fullPage: NotRequired[bool]
    format: NotRequired[Literal["png"] | Literal["jpeg"]]
    quality: NotRequired[float]
    maxBytes: NotRequired[float]


class CaptureScreenshotResult(TypedDict):
    sessionId: str
    screenshot: BoundedBinary


class UploadFileInput(TypedDict):
    name: str
    contentType: str
    base64: str


class UploadFilesInput(SessionIdInput):
    files: list[UploadFileInput]
    maxTotalBytes: NotRequired[float]


class UploadFilesResult(TypedDict):
    sessionId: str
    files: list[UploadFilesResultFilesItem]


class DownloadDTO(TypedDict):
    downloadId: str
    sessionId: str
    filename: str
    contentType: str
    byteCount: float
    checksum: str
    createdAt: str


class ListDownloadsInput(SessionIdInput):
    filename: NotRequired[str]
    contentType: NotRequired[str]
    limit: NotRequired[float]
    offset: NotRequired[float]


class ListDownloadsResult(TypedDict):
    sessionId: str
    downloads: list[DownloadDTO]
    page: BoundedCollection


class GetDownloadInput(TypedDict):
    downloadId: str
    maxBytes: NotRequired[float]


class GetDownloadResult(DownloadDTO):
    content: BoundedBinary


class GetSessionLogsInput(SessionIdInput):
    limit: NotRequired[float]
    maxBytes: NotRequired[float]


class SessionLogDTO(TypedDict):
    method: str
    pageId: float
    timestamp: float | None
    request: BoundedText
    response: BoundedText


class GetSessionLogsResult(TypedDict):
    sessionId: str
    logs: list[SessionLogDTO]
    page: BoundedCollection


class GetSessionReplayInput(SessionIdInput):
    limit: NotRequired[float]


class ReplayPageDTO(TypedDict):
    pageId: str
    startedAt: str | None
    endedAt: str | None
    playlistUrl: str


class GetSessionReplayResult(TypedDict):
    sessionId: str
    pages: list[ReplayPageDTO]
    page: BoundedCollection


class RawSessionLog(TypedDict):
    method: str
    pageId: float
    timestamp: float | None
    requestParams: Any
    requestBody: str
    responseResult: Any
    responseBody: str


class BoundedCollection(TypedDict):
    returned: int
    available: int | None
    limit: int
    truncated: bool
