"""Opt-in GitHub App auth checks. Never print credentials or vendor records."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from collections.abc import Awaitable, Callable, Mapping
from datetime import UTC, datetime
from typing import Any

import httpx
from render_lab_tasks_github.app_auth import APP_VARIABLES, TokenExchangeError
from render_lab_tasks_github.client import GitHubClient

TARGET_VARIABLES = ("TASKPACK_GITHUB_REPO",)
WRITE_VARIABLES = ("TASKPACK_GITHUB_ISSUE",)
TEST_LABEL = "taskpack-test"


class Recorder:
    """Records the auth type of each request. Keeps no token values."""

    def __init__(self) -> None:
        self.exchanges = 0
        self.api_auth: list[str] = []

    async def __call__(self, request: httpx.Request) -> None:
        if request.url.path.endswith("/access_tokens"):
            self.exchanges += 1
            return
        auth = request.headers.get("authorization", "")
        self.api_auth.append("installation" if auth.startswith("Bearer ghs_") else "other")


async def run_check(
    name: str, env: Mapping[str, str], operation: Callable[[GitHubClient], Awaitable[Any]]
) -> dict[str, Any]:
    recorder = Recorder()
    result: dict[str, Any] = {"check": name}
    async with httpx.AsyncClient(event_hooks={"request": [recorder]}) as http:
        try:
            output = await operation(GitHubClient(http, env=env))
        except Exception as error:
            # API errors can echo request data, so print only the type and status.
            result |= {
                "outcome": "error",
                "errorType": type(error).__name__,
                "httpStatus": getattr(error, "status", None),
            }
        else:
            result |= {"outcome": "ok", "count": len(output) if isinstance(output, list) else None}
    return result | {
        "exchanges": recorder.exchanges,
        "apiRequests": len(recorder.api_auth),
        "allInstallationToken": all(auth == "installation" for auth in recorder.api_auth),
    }


def passed(result: dict[str, Any], *, expect: str = "ok", error_type: str | None = None) -> bool:
    if expect == "ok":
        ok = result["outcome"] == "ok" and result["exchanges"] == 1
        return ok and bool(result["allInstallationToken"])
    return result["outcome"] == "error" and bool(result["errorType"] == error_type)


async def verify(env: Mapping[str, str], *, write: bool) -> list[dict[str, Any]]:
    # Drop GITHUB_TOKEN so that a success proves app auth.
    app_env = {name: env[name] for name in APP_VARIABLES if env.get(name)}
    owner, repo = env["TASKPACK_GITHUB_REPO"].split("/", 1)
    results: list[dict[str, Any]] = []

    async def reads(github: GitHubClient) -> list[str]:
        repository = (await github.get_repository({"owner": owner, "repo": repo}))["repository"]
        if repository["visibility"] == "public":
            raise ValueError("TASKPACK_GITHUB_REPO must be private to prove auth")
        await github.list_issues(owner, repo, None, 1)
        await github.search_code({"query": f"repo:{owner}/{repo} README", "limit": 1})
        return ["getRepository", "listIssues", "searchCode"]

    # One client for three operations, so one exchange also proves the cache.
    row = await run_check("privateReadsWithOneToken", app_env, reads)
    results.append(row | {"passed": passed(row)})

    async def get_repository(github: GitHubClient) -> Any:
        return await github.get_repository({"owner": owner, "repo": repo})

    wrong = {**app_env, "GITHUB_APP_INSTALLATION_ID": "1"}
    row = await run_check("wrongInstallationId", wrong, get_repository)
    results.append(
        row
        | {
            "passed": passed(row, expect="error", error_type=TokenExchangeError.__name__)
            and row["httpStatus"] == 404
            and row["apiRequests"] == 0
        }
    )

    partial = {"GITHUB_APP_ID": app_env["GITHUB_APP_ID"]}
    row = await run_check("partialAppVariables", partial, get_repository)
    results.append(
        row
        | {
            "passed": passed(row, expect="error", error_type=ValueError.__name__)
            and row["exchanges"] == 0
            and row["apiRequests"] == 0
        }
    )

    if write:
        issue = int(env["TASKPACK_GITHUB_ISSUE"])

        async def add_labels(github: GitHubClient) -> None:
            await github.add_labels(owner, repo, issue, [TEST_LABEL])

        row = await run_check("addLabels", app_env, add_labels)
        results.append(row | {"passed": passed(row), "label": TEST_LABEL, "issue": issue})
    return results


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Make real, read-only API calls")
    parser.add_argument("--write", action="store_true", help="Also add a label to the test issue")
    args = parser.parse_args()
    required = (*APP_VARIABLES, *TARGET_VARIABLES, *(WRITE_VARIABLES if args.write else ()))
    report: dict[str, Any] = {"checkedAt": datetime.now(UTC).isoformat()}
    if missing := [name for name in required if not os.environ.get(name)]:
        print(json.dumps(report | {"status": "blocked", "missing": missing}, indent=2))
        return 2
    if not args.run:
        print(json.dumps(report | {"status": "configured-not-run"}, indent=2))
        return 0
    results = await verify(os.environ, write=args.write)
    status = "passed" if all(row["passed"] for row in results) else "failed"
    print(json.dumps(report | {"status": status, "results": results}, indent=2))
    return 0 if status == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
