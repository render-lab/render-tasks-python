import pytest

from tests.batch_contracts import check_fixture, fixtures


@pytest.mark.parametrize("case", fixtures("cloudflare"))
async def test_ts_contract(case, ctx, monkeypatch):
    await check_fixture(case, ctx, monkeypatch)
