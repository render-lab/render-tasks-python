import httpx
import pytest
from render_lab_tasks_notion.client import Client


async def test_list_blocks_preserves_cursor_and_plain_text():
    async def page(request):
        assert request.url.params == httpx.QueryParams(page_size=1, start_cursor="previous")
        block = {
            "id": "p1",
            "type": "paragraph",
            "has_children": True,
            "paragraph": {"rich_text": [{"plain_text": "Approval"}]},
        }
        return httpx.Response(
            200, json={"results": [block], "has_more": True, "next_cursor": "next"}
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(page)) as http:
        client = Client(http, {"NOTION_TOKEN": "fixture"})
        result = await client.list_blocks({"pageId": "p", "limit": 1, "startCursor": "previous"})
        assert result == {
            "blocks": [{"id": "p1", "type": "paragraph", "text": "Approval", "hasChildren": True}],
            "hasMore": True,
            "nextCursor": "next",
        }
        with pytest.raises(ValueError, match="positive integer"):
            await client.list_blocks({"pageId": "p", "limit": 0})
