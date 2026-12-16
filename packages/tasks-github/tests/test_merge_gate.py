import json

import httpx
import pytest
from render_lab_tasks_github.client import GitHubClient


@pytest.mark.parametrize(
    "scenario",
    ["empty", "truncated", "overlap", "late failure", "green", "status only", "head moved"],
)
async def test_checked_head_and_complete_results(scenario):
    sha = "a" * 40
    pages = []
    merges = []

    def respond(request):
        path = request.url.path
        if path.endswith("/pulls/7"):
            return httpx.Response(200, json={"head": {"sha": sha}})
        if path.endswith("/merge"):
            merges.append(json.loads(request.content))
            if scenario == "head moved":
                return httpx.Response(409, json={"message": "Head changed"})
            return httpx.Response(200, json={"merged": True})
        assert f"/commits/{sha}/" in path
        if path.endswith("/status"):
            if scenario == "status only":
                return httpx.Response(200, json={"total_count": 1, "state": "success"})
            return httpx.Response(200, json={"total_count": 0, "state": "pending"})
        assert path.endswith("/check-runs")
        page = request.url.params["page"]
        pages.append(page)
        if scenario in ("empty", "status only"):
            return httpx.Response(200, json={"total_count": 0, "check_runs": []})
        run = {"status": "completed", "conclusion": "success"}
        if page == "1":
            runs = [dict(run, id=i) for i in range(1, 101)]
        else:
            if scenario == "late failure":
                run["conclusion"] = "failure"
            runs = (
                []
                if scenario == "truncated"
                else [dict(run, id=100 if scenario == "overlap" else 101)]
            )
        return httpx.Response(200, json={"total_count": 101, "check_runs": runs})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as http:
        result = GitHubClient(http, {}).merge_when_green({"repo": "o/r", "number": 7})
        if scenario == "head moved":
            with pytest.raises(RuntimeError, match="409"):
                await result
            assert merges == [{"sha": sha, "merge_method": "merge"}]
        elif scenario in ("green", "status only"):
            assert (await result)["merged"]
            assert merges == [{"sha": sha, "merge_method": "merge"}]
        else:
            with pytest.raises(
                RuntimeError, match="failing" if scenario == "late failure" else "pending"
            ):
                await result
            assert not merges
    assert pages == (["1"] if scenario in ("empty", "status only") else ["1", "2"])
