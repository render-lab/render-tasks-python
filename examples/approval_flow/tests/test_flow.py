from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

render = pytest.importorskip("render")
if not hasattr(render, "FlowContext"):
    pytest.skip("This example requires Render SDK 1.14+", allow_module_level=True)


@pytest.mark.parametrize("approved", [True, False])
async def test_waits_for_matching_approval(approved):
    from examples.approval_flow.main import approval_flow

    reads = 0

    async def step(name, fn, *args, **kwargs):
        nonlocal reads
        if name == "loadConfig":
            return fn(*args)
        reads += 1
        return ["U1"] if approved and reads == 2 else None

    thread = {"channel": "C1", "ts": "1.1"}
    ctx = SimpleNamespace(step=step, sleep=AsyncMock(), invoke=AsyncMock(return_value=thread))
    result = await approval_flow.func(ctx, {"channel": "C1"})
    assert result == {**thread, "approved": approved, "approvers": ["U1"] if approved else []}
    assert ctx.sleep.await_count == (1 if approved else 360)
    assert ctx.invoke.await_count == (2 if approved else 1)
