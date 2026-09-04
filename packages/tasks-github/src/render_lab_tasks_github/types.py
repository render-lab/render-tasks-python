from typing import Literal, NotRequired, TypedDict


class IssueDTO(TypedDict):
    number: int
    title: str
    body: str
    url: str
    labels: list[str]
    createdAt: str
    author: str | None


class ListNewIssuesInput(TypedDict):
    repo: str
    sinceISO: NotRequired[str]
    limit: NotRequired[int | None]


class ApplyLabelsInput(TypedDict):
    repo: str
    issueNumber: int
    labels: list[str]


class ApplyLabelsResult(TypedDict):
    issueNumber: int
    labels: list[str]


class OpenPRInput(TypedDict):
    repo: str
    title: str
    head: str
    base: str
    body: NotRequired[str]
    draft: NotRequired[bool]


class PullRequestDTO(TypedDict):
    number: float
    title: str
    url: str
    state: str
    merged: bool
    mergedAt: str | None
    author: str | None
    head: str
    base: str


class ReviewCommentInput(TypedDict):
    path: str
    position: NotRequired[float]
    line: NotRequired[float]
    side: NotRequired[Literal["LEFT"] | Literal["RIGHT"]]
    body: str


class ReviewPRInput(TypedDict):
    repo: str
    number: float
    event: Literal["APPROVE"] | Literal["REQUEST_CHANGES"] | Literal["COMMENT"]
    body: NotRequired[str]
    comments: NotRequired[list[ReviewCommentInput]]


class ReviewResult(TypedDict):
    number: float
    reviewId: float
    event: str


class MergeWhenGreenInput(TypedDict):
    repo: str
    number: float
    method: NotRequired[Literal["merge"] | Literal["squash"] | Literal["rebase"]]


class MergeResult(TypedDict):
    number: float
    merged: bool
    state: str
    sha: NotRequired[str]


class DispatchWorkflowInput(TypedDict):
    repo: str
    workflowId: str
    ref: str
    inputs: NotRequired[dict[str, str]]


class DispatchResult(TypedDict):
    workflowId: str
    ref: str
    dispatched: bool


class CreateIssueInput(TypedDict):
    repo: str
    title: str
    body: NotRequired[str]
    labels: NotRequired[list[str]]
    assignees: NotRequired[list[str]]


class GetIssueInput(TypedDict):
    repo: str
    number: float


class CommentOnIssueInput(TypedDict):
    repo: str
    number: float
    body: str


class CommentResult(TypedDict):
    id: float
    url: str


class UpdateIssueInput(TypedDict):
    repo: str
    number: float
    state: NotRequired[Literal["open"] | Literal["closed"]]
    body: NotRequired[str]
    assignees: NotRequired[list[str]]
    labels: NotRequired[list[str]]


class GetPRInput(TypedDict):
    repo: str
    number: float


class PullRequestDetailDTO(TypedDict):
    number: float
    title: str
    url: str
    state: str
    merged: bool
    mergeable: bool | None
    draft: bool
    head: str
    base: str
    author: str | None
    mergedAt: str | None
    mergedBy: str | None
    additions: float
    deletions: float
    comments: float


class GetFileContentsInput(TypedDict):
    repo: str
    path: str
    ref: NotRequired[str]


class FileContentsDTO(TypedDict):
    path: str
    content: str
    sha: str
    encoding: str


class CommitFileInput(TypedDict):
    repo: str
    path: str
    content: str
    message: str
    branch: NotRequired[str]
    sha: NotRequired[str]


class CommitFileResult(TypedDict):
    commitSha: str
    contentSha: str
    path: str


type RepositoryVisibility = Literal["public"] | Literal["private"] | Literal["internal"]


class RepositoryDTO(TypedDict):
    id: float
    nodeId: str
    owner: str
    name: str
    fullName: str
    htmlUrl: str
    cloneUrl: str
    sshUrl: str
    defaultBranch: str
    visibility: RepositoryVisibility
    isTemplate: bool
    archived: bool
    disabled: bool
    createdAt: str
    updatedAt: str
    pushedAt: str | None
    stars: float
    forks: float
    isFork: bool
    language: str | None
    topics: list[str]
    openIssues: float


class GetRepositoryInput(TypedDict):
    owner: str
    repo: str


class GetRepositoryResult(TypedDict):
    repository: RepositoryDTO


class EnsureOrganizationRepositoryInput(TypedDict):
    org: str
    name: str
    description: NotRequired[str]
    homepage: NotRequired[str]
    visibility: NotRequired[RepositoryVisibility]
    hasIssues: NotRequired[bool]
    hasProjects: NotRequired[bool]
    hasWiki: NotRequired[bool]
    hasDiscussions: NotRequired[bool]
    isTemplate: NotRequired[bool]
    autoInit: NotRequired[bool]
    gitignoreTemplate: NotRequired[str]
    licenseTemplate: NotRequired[str]


class EnsureOrganizationRepositoryResult(TypedDict):
    repository: RepositoryDTO
    created: bool


class UpdateRepositoryInput(TypedDict):
    owner: str
    repo: str
    name: NotRequired[str]
    description: NotRequired[str]
    homepage: NotRequired[str]
    visibility: NotRequired[RepositoryVisibility]
    defaultBranch: NotRequired[str]
    hasIssues: NotRequired[bool]
    hasProjects: NotRequired[bool]
    hasWiki: NotRequired[bool]
    hasDiscussions: NotRequired[bool]
    isTemplate: NotRequired[bool]
    archived: NotRequired[bool]


class UpdateRepositoryResult(TypedDict):
    repository: RepositoryDTO


class DeleteRepositoryInput(TypedDict):
    owner: str
    repo: str


class DeleteRepositoryResult(TypedDict):
    owner: str
    repo: str
    deleted: Literal[True]
    alreadyMissing: bool


class ListOrganizationRepositoriesInput(TypedDict):
    org: str
    type: NotRequired[
        Literal["all"]
        | Literal["public"]
        | Literal["private"]
        | Literal["forks"]
        | Literal["sources"]
        | Literal["member"]
    ]
    sort: NotRequired[
        Literal["created"] | Literal["updated"] | Literal["pushed"] | Literal["full_name"]
    ]
    direction: NotRequired[Literal["asc"] | Literal["desc"]]
    pageSize: NotRequired[float]
    startPage: NotRequired[float]
    limit: NotRequired[float]
    namePrefix: NotRequired[str]


class ListOrganizationRepositoriesResult(TypedDict):
    repositories: list[RepositoryDTO]
    nextPage: float | None


class GetBranchInput(TypedDict):
    owner: str
    repo: str
    branch: str


class BranchDTO(TypedDict):
    name: str
    commitSha: str
    protected: bool


class GetBranchResult(TypedDict):
    branch: BranchDTO


CreateBranchInput = TypedDict(
    "CreateBranchInput", {"owner": str, "repo": str, "branch": str, "from": NotRequired[str]}
)


class DeleteBranchInput(TypedDict):
    owner: str
    repo: str
    branch: str


class DeleteBranchResult(TypedDict):
    branch: str
    deleted: bool
    alreadyMissing: bool


class ListPRsInput(TypedDict):
    repo: str
    head: NotRequired[str]
    base: NotRequired[str]
    state: NotRequired[Literal["open"] | Literal["closed"] | Literal["all"]]
    limit: NotRequired[float]


class CreateBranchResult(TypedDict):
    branch: str
    sha: str
    created: bool


class CommitFilesFileInput(TypedDict):
    path: str
    content: str
    encoding: NotRequired[Literal["utf8"] | Literal["base64"]]
    mode: NotRequired[Literal["100644"] | Literal["100755"]]


class CommitFilesInput(TypedDict):
    owner: str
    repo: str
    branch: str
    message: str
    files: list[CommitFilesFileInput]
    expectedHeadSha: NotRequired[str]


class CommitFilesResult(TypedDict):
    commitSha: str
    treeSha: str
    branch: str
    fileCount: float


class SearchCodeInput(TypedDict):
    query: str
    limit: NotRequired[float]


class CodeHitDTO(TypedDict):
    repo: str
    path: str
    url: str


class SearchRepositoriesInput(TypedDict):
    query: str
    limit: NotRequired[float]


class ListTreeInput(TypedDict):
    repo: str
    ref: NotRequired[str]
    recursive: NotRequired[bool]


class ListTreeResult(TypedDict):
    paths: list[str]
    truncated: bool
