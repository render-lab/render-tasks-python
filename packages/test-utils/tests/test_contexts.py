from types import SimpleNamespace

import pytest
from render import Workflows
from render_lab_test_utils import fake_ctx, local_ctx


async def test_unexpected_dispatch_and_override():
    with pytest.raises(RuntimeError, match=r'unexpected ctx.run\("demo.leaf"\)'):
        await fake_ctx().run(SimpleNamespace(name="demo.leaf"))
    override = local_ctx()
    assert fake_ctx(override) is override


async def test_recursive_sync_and_async_bodies_receive_same_context():
    app = Workflows()
    seen = []

    @app.task(name="testutils.leaf")
    def leaf(ctx, value):
        seen.append(ctx)
        return value + 1

    @app.task(name="testutils.parent")
    async def parent(ctx, value):
        seen.append(ctx)
        return await ctx.run(leaf, value=value)

    ctx = local_ctx()
    assert await ctx.run(parent, 3) == 4
    assert seen == [ctx, ctx]
    with pytest.raises(TypeError, match="not a task definition"):
        await ctx.run(SimpleNamespace(name="bad"))
