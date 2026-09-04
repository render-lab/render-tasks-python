import json

import httpx
import pytest
from render_lab_tasks_jira.client import Client

ENV = {
    "JIRA_BASE_URL": "https://example.atlassian.net",
    "JIRA_EMAIL": "test@example.test",
    "JIRA_API_TOKEN": "test-token",
}


@pytest.mark.parametrize("limit", [None, 3.0])
async def test_enhanced_search_requests_dto_fields_and_only_one_page(limit):
    requests = []

    async def handle(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "issues": [
                    {"key": "TEST-1", "fields": {"summary": "Title", "status": {"name": "Open"}}}
                ],
                "isLast": False,
                "nextPageToken": "unused",
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as http:
        result = await Client(http, ENV).jql({"jql": "project=TEST", "limit": limit})
    assert result == [
        {
            "key": "TEST-1",
            "summary": "Title",
            "status": "Open",
            "url": "https://example.atlassian.net/browse/TEST-1",
        }
    ]
    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == "https://example.atlassian.net/rest/api/3/search/jql"
    assert json.loads(request.content) == {
        "jql": "project=TEST",
        "maxResults": 50 if limit is None else 3,
        "fields": ["summary", "status"],
    }


@pytest.mark.parametrize("limit", [-1, 1.5, True, "5", float("inf"), float("nan")])
async def test_invalid_limit_fails_before_credentials_or_http(limit):
    async with httpx.AsyncClient() as http:
        with pytest.raises(ValueError, match="non-negative integer"):
            await Client(http, {}).jql({"jql": "project=TEST", "limit": limit})


async def test_zero_limit_needs_no_credentials():
    async with httpx.AsyncClient() as http:
        assert await Client(http, {}).jql({"jql": "project=TEST", "limit": 0}) == []
