"""JSON contracts ported from the pinned TypeScript pack."""

from __future__ import annotations

from typing import Literal, NotRequired, TypedDict

from render_lab_tasks_core.bounded import BoundedBinary, BoundedText


class RawCodeExecutionErrorVariant1(TypedDict):
    name: str
    value: str
    traceback: str


class RawCodeExecutionArtifactsItem(TypedDict):
    contentType: Literal["image/png"] | Literal["image/jpeg"]
    bytes: bytes


class WriteFilesResultFilesItem(TypedDict):
    path: str
    byteCount: float


type SandboxStatus = Literal["running"] | Literal["paused"]

type CodeLanguage = (
    Literal["python"]
    | Literal["javascript"]
    | Literal["typescript"]
    | Literal["r"]
    | Literal["java"]
    | Literal["bash"]
)

type LogLevel = Literal["debug"] | Literal["info"] | Literal["warn"] | Literal["error"]


class SandboxDTO(TypedDict):
    sandboxId: str
    templateId: str
    status: SandboxStatus
    startedAt: str
    endAt: str
    metadata: dict[str, str]


class CreateSandboxInput(TypedDict):
    idempotencyKey: str
    template: NotRequired[str]
    timeoutMs: NotRequired[float]
    metadata: NotRequired[dict[str, str]]
    envs: NotRequired[dict[str, str]]
    allowInternetAccess: NotRequired[bool]


class CreateSandboxResult(SandboxDTO):
    created: bool


class SandboxIdInput(TypedDict):
    sandboxId: str


class PauseSandboxInput(SandboxIdInput):
    keepMemory: NotRequired[bool]


class SandboxLifecycleResult(TypedDict):
    sandboxId: str
    status: SandboxStatus | Literal["killed"]
    changed: bool


class RunCommandInput(SandboxIdInput):
    command: str
    cwd: NotRequired[str]
    envs: NotRequired[dict[str, str]]
    timeoutMs: NotRequired[float]
    maxOutputBytes: NotRequired[float]


class RunCommandResult(TypedDict):
    sandboxId: str
    exitCode: float
    stdout: BoundedText
    stderr: BoundedText


class RunCodeInput(SandboxIdInput):
    code: str
    language: NotRequired[CodeLanguage]
    envs: NotRequired[dict[str, str]]
    timeoutMs: NotRequired[float]
    maxOutputBytes: NotRequired[float]
    maxResultBytes: NotRequired[float]
    maxArtifactBytes: NotRequired[float]


class CodeErrorDTO(TypedDict):
    name: str
    value: str
    traceback: BoundedText


class CodeArtifactDTO(TypedDict):
    index: float
    content: BoundedBinary


class RunCodeResult(TypedDict):
    sandboxId: str
    executionCount: float | None
    textResults: list[BoundedText]
    artifacts: list[CodeArtifactDTO]
    stdout: BoundedText
    stderr: BoundedText
    error: CodeErrorDTO | None


class WriteFileInput(TypedDict):
    path: str
    encoding: Literal["utf8"] | Literal["base64"]
    content: str


class WriteFilesInput(SandboxIdInput):
    files: list[WriteFileInput]
    maxTotalBytes: NotRequired[float]


class WriteFilesResult(TypedDict):
    sandboxId: str
    files: list[WriteFilesResultFilesItem]


class ReadFileInput(SandboxIdInput):
    path: str
    encoding: NotRequired[Literal["utf8"] | Literal["base64"]]
    maxBytes: NotRequired[float]


class ReadFileResult(TypedDict):
    sandboxId: str
    path: str
    encoding: Literal["utf8"] | Literal["base64"]
    content: str
    byteCount: float
    returnedBytes: float
    maxBytes: float
    truncated: Literal[False]


class ListFilesInput(SandboxIdInput):
    path: str
    limit: NotRequired[float]


class FileEntryDTO(TypedDict):
    name: str
    path: str
    type: Literal["file"] | Literal["directory"] | Literal["symlink"] | Literal["other"]
    size: float


class ListFilesResult(TypedDict):
    sandboxId: str
    entries: list[FileEntryDTO]
    page: BoundedCollection


class GetSandboxLogsInput(SandboxIdInput):
    cursor: NotRequired[float]
    direction: NotRequired[Literal["forward"] | Literal["backward"]]
    level: NotRequired[LogLevel]
    search: NotRequired[str]
    limit: NotRequired[float]
    maxBytes: NotRequired[float]


class SandboxLogDTO(TypedDict):
    timestamp: str
    level: LogLevel
    message: BoundedText
    logger: str | None


class GetSandboxLogsResult(TypedDict):
    sandboxId: str
    logs: list[SandboxLogDTO]
    cursor: float | None
    page: BoundedCollection


class GetSandboxMetricsInput(SandboxIdInput):
    start: NotRequired[str]
    end: NotRequired[str]
    limit: NotRequired[float]


class SandboxMetricDTO(TypedDict):
    timestamp: str
    cpuUsedPct: float
    cpuCount: float
    memoryUsedBytes: float
    memoryTotalBytes: float
    diskUsedBytes: float
    diskTotalBytes: float


class GetSandboxMetricsResult(TypedDict):
    sandboxId: str
    metrics: list[SandboxMetricDTO]
    page: BoundedCollection


class RawCodeExecution(TypedDict):
    executionCount: float | None
    textResults: list[str]
    artifacts: list[RawCodeExecutionArtifactsItem]
    stdout: str
    stderr: str
    error: RawCodeExecutionErrorVariant1 | None


class BoundedCollection(TypedDict):
    returned: int
    available: int | None
    limit: int
    truncated: bool
