"""simplify_property reads a relation column as a list of related page ids.

Mirrors the TypeScript assertions in render-lab/render-tasks PR #28. A rollup
column stands in for the unmodeled types, which still flatten to None.
"""

from render_lab_tasks_notion.client import page, simplify_property


def test_a_relation_reads_as_its_related_page_ids():
    prop = {"type": "relation", "relation": [{"id": "page-a"}, {"id": "page-b"}]}
    assert simplify_property(prop) == ["page-a", "page-b"]


def test_an_empty_relation_reads_as_an_empty_list():
    assert simplify_property({"type": "relation", "relation": []}) == []
    assert simplify_property({"type": "relation", "relation": None}) == []


def test_an_unmodeled_type_still_reads_as_none():
    assert simplify_property({"type": "rollup", "rollup": {"type": "number"}}) is None


def test_a_relation_column_reaches_the_page_dto():
    raw = {
        "id": "p-1",
        "url": "https://www.notion.so/p-1",
        "created_time": "2026-01-01T00:00:00.000Z",
        "last_edited_time": "2026-01-01T00:00:00.000Z",
        "properties": {
            "Name": {"type": "title", "title": [{"plain_text": "Link"}]},
            "People": {"type": "relation", "relation": [{"id": "person-1"}]},
        },
    }
    assert page(raw)["properties"]["People"] == ["person-1"]
