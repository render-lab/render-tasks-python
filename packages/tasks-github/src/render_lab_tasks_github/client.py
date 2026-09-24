"""The injected GitHub interface and its async REST adapter."""

import asyncio
import base64
import os
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from typing import Any, Protocol
from urllib.parse import quote

import httpx
from render_lab_tasks_core.http import ApiError, HttpClient, enc, js_string, nullish, pick, query

from . import types as t
from .app_auth import InstallationAuth, TokenExchangeError, app_config_from_env
from .types import IssueDTO


class GitHubPort(Protocol):
    async def list_issues(
        self, owner: str, repo: str, since_iso: str | None, limit: int
    ) -> list[IssueDTO]: ...

    async def add_labels(
        self, owner: str, repo: str, issue_number: int, labels: list[str]
    ) -> None: ...

    async def comment_on_issue(self, input: t.CommentOnIssueInput) -> t.CommentResult: ...
    async def commit_file(self, input: t.CommitFileInput) -> t.CommitFileResult: ...
    async def commit_files(self, input: t.CommitFilesInput) -> t.CommitFilesResult: ...
    async def create_branch(self, input: t.CreateBranchInput) -> t.CreateBranchResult: ...
    async def create_issue(self, input: t.CreateIssueInput) -> t.IssueDTO: ...
    async def delete_branch(self, input: t.DeleteBranchInput) -> t.DeleteBranchResult: ...
    async def delete_repository(
        self, input: t.DeleteRepositoryInput
    ) -> t.DeleteRepositoryResult: ...
    async def dispatch_workflow(self, input: t.DispatchWorkflowInput) -> t.DispatchResult: ...
    async def ensure_organization_repository(
        self, input: t.EnsureOrganizationRepositoryInput
    ) -> t.EnsureOrganizationRepositoryResult: ...
    async def get_branch(self, input: t.GetBranchInput) -> t.GetBranchResult: ...
    async def get_file_contents(self, input: t.GetFileContentsInput) -> t.FileContentsDTO: ...
    async def get_issue(self, input: t.GetIssueInput) -> t.IssueDTO: ...
    async def get_pr(self, input: t.GetPRInput) -> t.PullRequestDetailDTO: ...
    async def get_repository(self, input: t.GetRepositoryInput) -> t.GetRepositoryResult: ...
    async def list_organization_repositories(
        self, input: t.ListOrganizationRepositoriesInput
    ) -> t.ListOrganizationRepositoriesResult: ...
    async def list_prs(self, input: t.ListPRsInput) -> list[t.PullRequestDTO]: ...
    async def list_tree(self, input: t.ListTreeInput) -> t.ListTreeResult: ...
    async def merge_when_green(self, input: t.MergeWhenGreenInput) -> t.MergeResult: ...
    async def open_pr(self, input: t.OpenPRInput) -> t.PullRequestDTO: ...
    async def review_pr(self, input: t.ReviewPRInput) -> t.ReviewResult: ...
    async def search_code(self, input: t.SearchCodeInput) -> list[t.CodeHitDTO]: ...
    async def search_repositories(
        self, input: t.SearchRepositoriesInput
    ) -> list[t.RepositoryDTO]: ...
    async def update_issue(self, input: t.UpdateIssueInput) -> t.IssueDTO: ...
    async def update_repository(
        self, input: t.UpdateRepositoryInput
    ) -> t.UpdateRepositoryResult: ...


@dataclass(frozen=True)
class GitHubDeps:
    github: GitHubPort


def parse_repo(repo: str) -> tuple[str, str]:
    match = re.fullmatch(r"([^/\s]+)/([^/\s]+)", repo.strip())
    if match is None:
        raise ValueError(f'Invalid repo "{repo}". Expected "owner/name".')
    return match[1], match[2]


def to_issue_dto(raw: dict[str, Any]) -> IssueDTO:
    labels = [label if isinstance(label, str) else label.get("name") for label in raw["labels"]]
    return {
        "number": raw["number"],
        "title": raw["title"],
        "body": raw.get("body") or "",
        "url": raw["html_url"],
        "labels": [label for label in labels if label],
        "createdAt": raw["created_at"],
        "author": (raw.get("user") or {}).get("login"),
    }


def repo_path(owner: str, repo: str) -> str:
    return "/repos/" + enc(owner) + "/" + enc(repo)


def combined_path(repo: str) -> str:
    return repo_path(*parse_repo(repo))


def pull(raw: Any, *, listed: bool = False) -> t.PullRequestDTO:
    return {
        "number": raw["number"],
        "title": raw["title"],
        "url": raw["html_url"],
        "state": raw["state"],
        "merged": raw.get("merged_at") is not None if listed else nullish(raw.get("merged"), False),
        "mergedAt": raw.get("merged_at"),
        "author": (raw.get("user") or {}).get("login"),
        "head": raw["head"]["ref"],
        "base": raw["base"]["ref"],
    }


def repository(raw: Any) -> t.RepositoryDTO:
    return {
        "id": raw["id"],
        "nodeId": nullish(raw.get("node_id"), ""),
        "owner": nullish((raw.get("owner") or {}).get("login"), raw["full_name"].split("/")[0]),
        "name": raw["name"],
        "fullName": raw["full_name"],
        "htmlUrl": raw["html_url"],
        "cloneUrl": nullish(raw.get("clone_url"), ""),
        "sshUrl": nullish(raw.get("ssh_url"), ""),
        "defaultBranch": nullish(raw.get("default_branch"), ""),
        "visibility": nullish(raw.get("visibility"), "private" if raw.get("private") else "public"),
        "isTemplate": nullish(raw.get("is_template"), False),
        "archived": nullish(raw.get("archived"), False),
        "disabled": nullish(raw.get("disabled"), False),
        "createdAt": nullish(raw.get("created_at"), ""),
        "updatedAt": nullish(raw.get("updated_at"), ""),
        "pushedAt": raw.get("pushed_at"),
        "stars": nullish(raw.get("stargazers_count"), 0),
        "forks": nullish(raw.get("forks_count"), 0),
        "isFork": nullish(raw.get("fork"), False),
        "language": raw.get("language"),
        "topics": nullish(raw.get("topics"), []),
        "openIssues": nullish(raw.get("open_issues_count"), 0),
    }


def repo_body(input: Mapping[str, Any], create: bool = False) -> dict[str, Any]:
    fields = {
        "name": "name",
        "description": "description",
        "homepage": "homepage",
        "visibility": "visibility",
        "hasIssues": "has_issues",
        "hasProjects": "has_projects",
        "hasWiki": "has_wiki",
        "hasDiscussions": "has_discussions",
        "isTemplate": "is_template",
    }
    fields.update(
        {
            "autoInit": "auto_init",
            "gitignoreTemplate": "gitignore_template",
            "licenseTemplate": "license_template",
        }
        if create
        else {"defaultBranch": "default_branch", "archived": "archived"}
    )
    return {dst: input[src] for src, dst in fields.items() if src in input}


def compatible(existing: t.RepositoryDTO, input: t.EnsureOrganizationRepositoryInput) -> None:
    problems = [
        f"{key} is {js_string(existing.get(key))}"
        for key in ("visibility", "isTemplate")
        if key in input and existing.get(key) != input.get(key)
    ]
    if problems:
        raise ValueError(
            f"Existing repository {existing['fullName']} is incompatible: {', '.join(problems)}."
        )


class _RetryingHttpClient(HttpClient):
    """Retry each call through the client's new-token 401 policy."""

    def __init__(self, github: "GitHubClient", *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.github = github

    async def call(self, path: str, **kwargs: Any) -> Any:
        call = super().call
        return await self.github._retry(lambda: call(path, **kwargs))


class GitHubClient:
    """Caller owns the injected HTTP client; construction reads no credentials."""

    def __init__(
        self,
        http: httpx.AsyncClient,
        env: Mapping[str, str] | None = None,
        *,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.http = http
        self.env = os.environ if env is None else env
        self.clock, self.sleep = clock, sleep
        self._app_auth: InstallationAuth | None = None
        self.api = _RetryingHttpClient(
            self,
            http,
            "https://api.github.com",
            auth=self._api_headers,
            label="GitHub API",
        )

    def _app(self) -> InstallationAuth | None:
        if self._app_auth is None and (app := app_config_from_env(self.env)):
            self._app_auth = InstallationAuth(self.http, app, clock=self.clock, sleep=self.sleep)
        return self._app_auth

    async def _token(self) -> str | None:
        """Prefer GitHub App auth, then GITHUB_TOKEN, then no auth."""
        if app := self._app():
            return await app.token()
        return self.env.get("GITHUB_TOKEN") or None

    async def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token := await self._token():
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def _api_headers(self) -> dict[str, str]:
        return {**await self._headers(), "Content-Type": "application/json; charset=utf-8"}

    async def _retry[T](self, send: Callable[[], Awaitable[T]]) -> T:
        app = self._app()
        return await (app.retry_new_token(send) if app else send())

    async def _send(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        response = await self.http.request(method, url, headers=await self._headers(), **kwargs)
        response.raise_for_status()
        return response

    def _issues_url(self, owner: str, repo: str) -> str:
        return f"https://api.github.com/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/issues"

    async def list_issues(
        self, owner: str, repo: str, since_iso: str | None, limit: int
    ) -> list[IssueDTO]:
        issues: list[IssueDTO] = []
        page = 1
        while len(issues) < limit:
            params: dict[str, str | int] = {
                "state": "open",
                "sort": "created",
                "direction": "desc",
                "per_page": 100,
                "page": page,
            }
            if since_iso:
                params["since"] = since_iso
            url = self._issues_url(owner, repo)
            response = await self._retry(partial(self._send, "GET", url, params=params))
            for raw in response.json():
                if raw.get("pull_request") is not None:
                    continue
                issues.append(to_issue_dto(raw))
                if len(issues) == limit:
                    return issues
            if "next" not in response.links:
                break
            # Keep pagination on the configured GitHub endpoint; never forward
            # credentials to an arbitrary URL in a response header.
            page += 1
        return issues

    async def add_labels(self, owner: str, repo: str, issue_number: int, labels: list[str]) -> None:
        if not labels:
            return
        url = f"{self._issues_url(owner, repo)}/{issue_number}/labels"
        await self._retry(partial(self._send, "POST", url, json={"labels": labels}))

    async def open_pr(self, input: t.OpenPRInput) -> t.PullRequestDTO:
        raw = await self.api.call(
            combined_path(input["repo"]) + "/pulls",
            method="POST",
            body=pick(input, "title", "head", "base", "body", "draft"),
        )
        return pull(raw)

    async def review_pr(self, input: t.ReviewPRInput) -> t.ReviewResult:
        body: dict[str, Any] = {"event": input["event"]}
        if input.get("body") is not None:
            body["body"] = input["body"]
        if input.get("comments"):
            body["comments"] = input["comments"]
        raw = await self.api.call(
            combined_path(input["repo"]) + "/pulls/" + enc(input["number"]) + "/reviews",
            method="POST",
            body=body,
        )
        return {"number": input["number"], "reviewId": raw["id"], "event": input["event"]}

    async def merge_when_green(self, input: t.MergeWhenGreenInput) -> t.MergeResult:
        path = combined_path(input["repo"])
        number = input["number"]
        pr = await self.api.call(path + "/pulls/" + enc(number))
        ref = enc(pr["head"]["sha"])
        checks = await self.api.call(path + "/commits/" + ref + "/check-runs?per_page=100")
        status = await self.api.call(path + "/commits/" + ref + "/status")
        pending = any(run["status"] != "completed" for run in checks["check_runs"])
        failing = any(
            run.get("conclusion") in ("failure", "timed_out", "cancelled", "action_required")
            for run in checks["check_runs"]
        )
        state = "pending" if pending else "failing" if failing else "green"
        if state == "green" and status["total_count"] > 0:
            state = (
                "failing"
                if status["state"] in ("failure", "error")
                else "pending"
                if status["state"] == "pending"
                else "green"
            )
        if state != "green":
            raise RuntimeError(f"PR #{js_string(number)} checks {state}")
        raw = await self.api.call(
            path + "/pulls/" + enc(number) + "/merge",
            method="PUT",
            body={"merge_method": nullish(input.get("method"), "merge")},
        )
        result: t.MergeResult = {
            "number": number,
            "merged": raw["merged"],
            "state": "closed" if raw["merged"] else "open",
        }
        if raw.get("sha"):
            result["sha"] = raw["sha"]
        return result

    async def dispatch_workflow(self, input: t.DispatchWorkflowInput) -> t.DispatchResult:
        await self.api.call(
            combined_path(input["repo"])
            + "/actions/workflows/"
            + enc(input["workflowId"])
            + "/dispatches",
            method="POST",
            body=pick(input, "ref", "inputs"),
        )
        return {"workflowId": input["workflowId"], "ref": input["ref"], "dispatched": True}

    async def _search(self, kind: str, value: str, limit: float) -> list[Any]:
        try:
            raw = await self.api.call(
                "/search/"
                + kind
                + "?"
                + query(
                    {
                        "q": value,
                        "per_page": limit,
                        **({"sort": "stars"} if kind == "repositories" else {}),
                    }
                )
            )
            return list(raw["items"][: int(limit)])
        except TokenExchangeError:
            raise
        except ApiError as error:
            if error.status == 401 or "requires authentication" in str(error).lower():
                raise ValueError(
                    "GitHub search requires GITHUB_TOKEN or GitHub App auth (code and "
                    "repository search are authenticated endpoints)"
                ) from None
            raise

    async def search_code(self, input: t.SearchCodeInput) -> list[t.CodeHitDTO]:
        rows = await self._search("code", input["query"], nullish(input.get("limit"), 30))
        return [
            {"repo": r["repository"]["full_name"], "path": r["path"], "url": r["html_url"]}
            for r in rows
        ]

    async def search_repositories(self, input: t.SearchRepositoriesInput) -> list[t.RepositoryDTO]:
        rows = await self._search("repositories", input["query"], nullish(input.get("limit"), 30))
        return [repository(r) for r in rows]

    async def create_issue(self, input: t.CreateIssueInput) -> t.IssueDTO:
        return to_issue_dto(
            await self.api.call(
                combined_path(input["repo"]) + "/issues",
                method="POST",
                body=pick(input, "title", "body", "labels", "assignees"),
            )
        )

    async def get_issue(self, input: t.GetIssueInput) -> t.IssueDTO:
        return to_issue_dto(
            await self.api.call(combined_path(input["repo"]) + "/issues/" + enc(input["number"]))
        )

    async def comment_on_issue(self, input: t.CommentOnIssueInput) -> t.CommentResult:
        raw = await self.api.call(
            combined_path(input["repo"]) + "/issues/" + enc(input["number"]) + "/comments",
            method="POST",
            body={"body": input["body"]},
        )
        return {"id": raw["id"], "url": raw["html_url"]}

    async def update_issue(self, input: t.UpdateIssueInput) -> t.IssueDTO:
        return to_issue_dto(
            await self.api.call(
                combined_path(input["repo"]) + "/issues/" + enc(input["number"]),
                method="PATCH",
                body={
                    k: v
                    for k, v in pick(input, "state", "body", "assignees", "labels").items()
                    if v is not None
                },
            )
        )

    async def get_pr(self, input: t.GetPRInput) -> t.PullRequestDetailDTO:
        raw = await self.api.call(combined_path(input["repo"]) + "/pulls/" + enc(input["number"]))
        return {
            **pull(raw),
            "mergeable": raw.get("mergeable"),
            "draft": nullish(raw.get("draft"), False),
            "mergedBy": (raw.get("merged_by") or {}).get("login"),
            "additions": nullish(raw.get("additions"), 0),
            "deletions": nullish(raw.get("deletions"), 0),
            "comments": nullish(raw.get("comments"), 0),
        }

    async def get_file_contents(self, input: t.GetFileContentsInput) -> t.FileContentsDTO:
        raw = await self.api.call(
            combined_path(input["repo"])
            + "/contents/"
            + quote(input["path"], safe="/")
            + ("?" + query({"ref": input["ref"]}) if input.get("ref") else "")
        )
        if isinstance(raw, list) or raw.get("type") != "file":
            raise ValueError(
                f'"{input["path"]}" is not a file (got '
                f'"{"directory" if isinstance(raw, list) else raw.get("type")}").'
            )
        content = (
            base64.b64decode(raw["content"]).decode("utf-8", errors="replace")
            if raw["encoding"] == "base64"
            else raw["content"]
        )
        return {"path": raw["path"], "content": content, "sha": raw["sha"], "encoding": "utf-8"}

    async def commit_file(self, input: t.CommitFileInput) -> t.CommitFileResult:
        path = combined_path(input["repo"]) + "/contents/" + quote(input["path"], safe="/")
        sha = input.get("sha")
        if sha is None:
            try:
                current = await self.api.call(
                    path + ("?" + query({"ref": input["branch"]}) if input.get("branch") else "")
                )
                if isinstance(current, dict):
                    sha = current.get("sha")
            except ApiError as error:
                if error.status != 404:
                    raise
        body = {
            "message": input["message"],
            "content": base64.b64encode(input["content"].encode()).decode(),
        }
        if input.get("branch"):
            body["branch"] = input["branch"]
        if sha:
            body["sha"] = sha
        raw = await self.api.call(path, method="PUT", body=body)
        return {
            "commitSha": nullish(raw["commit"].get("sha"), ""),
            "contentSha": nullish((raw.get("content") or {}).get("sha"), ""),
            "path": input["path"],
        }

    async def get_repository(self, input: t.GetRepositoryInput) -> t.GetRepositoryResult:
        return {
            "repository": repository(await self.api.call(repo_path(input["owner"], input["repo"])))
        }

    async def update_repository(self, input: t.UpdateRepositoryInput) -> t.UpdateRepositoryResult:
        return {
            "repository": repository(
                await self.api.call(
                    repo_path(input["owner"], input["repo"]), method="PATCH", body=repo_body(input)
                )
            )
        }

    async def ensure_organization_repository(
        self, input: t.EnsureOrganizationRepositoryInput
    ) -> t.EnsureOrganizationRepositoryResult:
        async def existing() -> t.RepositoryDTO:
            result = repository(await self.api.call(repo_path(input["org"], input["name"])))
            compatible(result, input)
            return result

        try:
            return {"repository": await existing(), "created": False}
        except ApiError as error:
            if error.status != 404:
                raise
        try:
            result = repository(
                await self.api.call(
                    "/orgs/" + enc(input["org"]) + "/repos",
                    method="POST",
                    body=repo_body(input, True),
                )
            )
            return {"repository": result, "created": True}
        except Exception as error:
            try:
                return {"repository": await existing(), "created": True}
            except Exception:
                raise error from None

    async def delete_repository(self, input: t.DeleteRepositoryInput) -> t.DeleteRepositoryResult:
        missing = False
        try:
            await self.api.call(repo_path(input["owner"], input["repo"]), method="DELETE")
        except ApiError as error:
            if error.status != 404:
                raise
            missing = True
        return {
            "owner": input["owner"],
            "repo": input["repo"],
            "deleted": True,
            "alreadyMissing": missing,
        }

    async def list_organization_repositories(
        self, input: t.ListOrganizationRepositoriesInput
    ) -> t.ListOrganizationRepositoriesResult:
        size = nullish(input.get("pageSize"), 100)
        limit = nullish(input.get("limit"), 100)
        page = nullish(input.get("startPage"), 1)
        if size <= 0:
            raise ValueError("pageSize must be positive")
        repositories: list[t.RepositoryDTO] = []
        while len(repositories) < limit:
            raw = await self.api.call(
                "/orgs/"
                + enc(input["org"])
                + "/repos?"
                + query(
                    {
                        "type": nullish(input.get("type"), "all"),
                        **pick(input, "sort", "direction"),
                        "per_page": size,
                        "page": page,
                    }
                )
            )
            for row in raw:
                dto = repository(row)
                if input.get("namePrefix") and not dto["name"].startswith(input["namePrefix"]):
                    continue
                repositories.append(dto)
                if len(repositories) >= limit:
                    break
            if len(raw) < size:
                return {"repositories": repositories, "nextPage": None}
            page += 1
        return {"repositories": repositories, "nextPage": page}

    async def get_branch(self, input: t.GetBranchInput) -> t.GetBranchResult:
        raw = await self.api.call(
            repo_path(input["owner"], input["repo"]) + "/branches/" + enc(input["branch"])
        )
        return {
            "branch": {
                "name": raw["name"],
                "commitSha": raw["commit"]["sha"],
                "protected": nullish(raw.get("protected"), False),
            }
        }

    async def _ref(self, path: str, branch: str) -> tuple[str, str]:
        ref = await self.api.call(path + "/git/ref/heads/" + quote(branch, safe="/"))
        commit = await self.api.call(path + "/git/commits/" + enc(ref["object"]["sha"]))
        return ref["object"]["sha"], commit["tree"]["sha"]

    async def create_branch(self, input: t.CreateBranchInput) -> t.CreateBranchResult:
        path = repo_path(input["owner"], input["repo"])
        source = input.get("from")
        if source is None:
            source = (await self.api.call(path))["default_branch"]
        sha, _ = await self._ref(path, source)
        try:
            await self.api.call(
                path + "/git/refs",
                method="POST",
                body={"ref": "refs/heads/" + input["branch"], "sha": sha},
            )
            return {"branch": input["branch"], "sha": sha, "created": True}
        except ApiError as error:
            if error.status != 422 or "already exists" not in str(error).lower():
                raise
        existing, _ = await self._ref(path, input["branch"])
        return {"branch": input["branch"], "sha": existing, "created": False}

    async def delete_branch(self, input: t.DeleteBranchInput) -> t.DeleteBranchResult:
        missing = False
        try:
            await self.api.call(
                repo_path(input["owner"], input["repo"])
                + "/git/refs/heads/"
                + quote(input["branch"], safe="/"),
                method="DELETE",
            )
        except ApiError as error:
            if error.status != 404 and not (
                error.status == 422 and "does not exist" in str(error).lower()
            ):
                raise
            missing = True
        return {"branch": input["branch"], "deleted": True, "alreadyMissing": missing}

    async def list_prs(self, input: t.ListPRsInput) -> list[t.PullRequestDTO]:
        owner, repo = parse_repo(input["repo"])
        params = {
            "state": nullish(input.get("state"), "open"),
            "per_page": nullish(input.get("limit"), 30),
        }
        if input.get("head"):
            params["head"] = owner + ":" + input["head"]
        if input.get("base"):
            params["base"] = input["base"]
        return [
            pull(row, listed=True)
            for row in await self.api.call(repo_path(owner, repo) + "/pulls?" + query(params))
        ]

    async def list_tree(self, input: t.ListTreeInput) -> t.ListTreeResult:
        path = combined_path(input["repo"])
        ref = input.get("ref")
        if ref is None:
            ref = (await self.api.call(path))["default_branch"]
        raw = await self.api.call(
            path
            + "/git/trees/"
            + enc(ref)
            + ("?recursive=1" if nullish(input.get("recursive"), True) else "")
        )
        return {
            "paths": [e["path"] for e in raw["tree"] if e.get("type") == "blob" and e.get("path")],
            "truncated": nullish(raw.get("truncated"), False),
        }

    async def commit_files(self, input: t.CommitFilesInput) -> t.CommitFilesResult:
        files = input["files"]
        if not files:
            raise ValueError("github.commitFiles requires at least one file.")
        seen: set[str] = set()
        total = 0
        for file in files:
            name = file["path"]
            if not name or name.startswith("/") or ".." in name.split("/"):
                raise ValueError(f'Invalid repository path "{name}".')
            if name in seen:
                raise ValueError(f'Duplicate file path "{name}".')
            seen.add(name)
            total += (
                len(base64.b64decode(file["content"]))
                if file.get("encoding") == "base64"
                else len(file["content"].encode())
            )
        if total > 3500000:
            raise ValueError(
                f"github.commitFiles payload is {total} bytes, above the maxBytes "
                f"limit of 3500000. Narrow the request or write it to an external "
                f"destination and return a reference."
            )
        path = repo_path(input["owner"], input["repo"])
        head, base_tree = await self._ref(path, input["branch"])
        if "expectedHeadSha" in input and input["expectedHeadSha"] != head:
            raise ValueError(
                f"github.commitFiles expected head {input['expectedHeadSha']}, but "
                f"branch {input['branch']} is at {head}."
            )
        tree = []
        for file in files:
            blob = await self.api.call(
                path + "/git/blobs",
                method="POST",
                body={
                    "content": file["content"],
                    "encoding": "base64" if file.get("encoding") == "base64" else "utf-8",
                },
            )
            tree.append(
                {
                    "path": file["path"],
                    "mode": nullish(file.get("mode"), "100644"),
                    "type": "blob",
                    "sha": blob["sha"],
                }
            )
        new_tree = await self.api.call(
            path + "/git/trees", method="POST", body={"base_tree": base_tree, "tree": tree}
        )
        commit = await self.api.call(
            path + "/git/commits",
            method="POST",
            body={"message": input["message"], "tree": new_tree["sha"], "parents": [head]},
        )
        await self.api.call(
            path + "/git/refs/heads/" + quote(input["branch"], safe="/"),
            method="PATCH",
            body={"sha": commit["sha"]},
        )
        return {
            "commitSha": commit["sha"],
            "treeSha": new_tree["sha"],
            "branch": input["branch"],
            "fileCount": len(files),
        }


@asynccontextmanager
async def github_dependencies(deps: GitHubDeps | None) -> AsyncIterator[GitHubDeps]:
    if deps is not None:
        yield deps
    else:
        async with httpx.AsyncClient(
            timeout=30, transport=httpx.AsyncHTTPTransport(retries=0)
        ) as http:
            yield GitHubDeps(github=GitHubClient(http))
