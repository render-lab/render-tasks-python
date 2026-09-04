import json
from unittest.mock import AsyncMock

import httpx
import pytest
from render_lab_tasks_github.client import GitHubClient, GitHubDeps, parse_repo
from render_lab_tasks_github.tasks import apply_labels_impl, list_new_issues_impl


def issue(number, **overrides):
    return {
        "number": number,
        "title": f"Issue {number}",
        "body": None,
        "html_url": f"https://github.com/o/r/issues/{number}",
        "labels": ["bug", {"name": "triage"}, {"name": None}],
        "created_at": "2026-09-01T00:00:00Z",
        "user": None,
        **overrides,
    }


async def test_pagination_filters_prs_before_limit_and_maps_json(ctx):
    requests = []

    def handler(request):
        requests.append(request)
        assert request.url.params["since"] == "2026-09-01T00:00:00Z"
        assert request.url.params["per_page"] == "100"
        assert request.url.params["sort"] == "created"
        assert "authorization" not in request.headers
        if request.url.params["page"] == "1":
            return httpx.Response(
                200,
                json=[issue(4, pull_request={}), issue(3)],
                headers={"Link": '<https://api.github.com/repos/o/r/issues?page=2>; rel="next"'},
            )
        return httpx.Response(200, json=[issue(2), issue(1)])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        result = await list_new_issues_impl(
            ctx,
            {"repo": " o/r ", "sinceISO": "2026-09-01T00:00:00Z", "limit": 2},
            deps=GitHubDeps(GitHubClient(http, env={})),
        )
    assert [value["number"] for value in result] == [3, 2]
    assert result[0] == {
        "number": 3,
        "title": "Issue 3",
        "body": "",
        "url": "https://github.com/o/r/issues/3",
        "labels": ["bug", "triage"],
        "createdAt": "2026-09-01T00:00:00Z",
        "author": None,
    }
    assert json.loads(json.dumps(result)) == result
    assert len(requests) == 2


async def test_more_than_one_hundred_issues(ctx):
    def handler(request):
        if request.url.params["page"] == "1":
            return httpx.Response(
                200,
                json=[issue(n) for n in range(150, 50, -1)],
                headers={"Link": '<https://api.github.com/repos/o/r/issues?page=2>; rel="next"'},
            )
        return httpx.Response(200, json=[issue(n) for n in range(50, 0, -1)])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        result = await list_new_issues_impl(
            ctx, {"repo": "o/r", "limit": 120}, deps=GitHubDeps(GitHubClient(http))
        )
    assert len(result) == 120
    assert result[-1]["number"] == 31


@pytest.mark.parametrize("options", [{}, {"limit": None}])
async def test_default_limit_and_injected_port(ctx, options):
    port = AsyncMock()
    port.list_issues.return_value = []
    assert await list_new_issues_impl(ctx, {"repo": "o/r", **options}, deps=GitHubDeps(port)) == []
    port.list_issues.assert_awaited_once_with("o", "r", None, 50)


@pytest.mark.parametrize("repo", ["invalid", "a/b/c", "a b/c", "a/", " /b"])
def test_invalid_repo(repo):
    with pytest.raises(ValueError, match="owner/name"):
        parse_repo(repo)


@pytest.mark.parametrize("limit", [-1, True, 1.5])
async def test_invalid_limit_fails_before_network(ctx, limit):
    with pytest.raises(ValueError, match="nonnegative integer"):
        await list_new_issues_impl(ctx, {"repo": "o/r", "limit": limit})


async def test_zero_limit_needs_no_http(ctx):
    assert await list_new_issues_impl(ctx, {"repo": "o/r", "limit": 0}) == []


async def test_labels_lazy_auth_and_empty_noop(ctx):
    env = {}
    requests = []

    def handler(request):
        requests.append(request)
        assert request.headers["authorization"] == "Bearer fixture-token"
        assert request.url.path == "/repos/o/r/issues/7/labels"
        assert json.loads(request.content) == {"labels": ["bug"]}
        return httpx.Response(200, json=[])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        deps = GitHubDeps(GitHubClient(http, env))
        env["GITHUB_TOKEN"] = "fixture-token"
        result = await apply_labels_impl(
            ctx, {"repo": "o/r", "issueNumber": 7, "labels": ["bug"]}, deps=deps
        )
        await apply_labels_impl(ctx, {"repo": "o/r", "issueNumber": 7, "labels": []}, deps=deps)
    assert result == {"issueNumber": 7, "labels": ["bug"]}
    assert len(requests) == 1


@pytest.mark.parametrize("status", [401, 403, 429, 500])
async def test_http_failure_is_one_attempt(ctx, status):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(status, json={"message": "fixture failure"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(httpx.HTTPStatusError):
            await list_new_issues_impl(ctx, {"repo": "o/r"}, deps=GitHubDeps(GitHubClient(http)))
    assert len(requests) == 1
