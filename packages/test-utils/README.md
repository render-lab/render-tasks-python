# render-lab-test-utils

<!-- verification:start -->
> **Experimental · Supporting package**
> This library registers no tasks. Pin a version. APIs can change.
> [How task packs are tested](https://render-tasks-website.onrender.com/status/#verification)
<!-- verification:end -->

Registration-free test contexts for `render` 1.x (1.0.1 and later). No credentials or network.

```python
from render_lab_test_utils import fake_ctx, local_ctx

ctx = fake_ctx()  # Any unexpected ctx.run fails loudly.
# await some_impl(ctx, input, deps=fakes)

ctx = local_ctx()  # Execute task.func(ctx, ...) recursively in this process.
# await ctx.run(composed_task, input)
```

`fake_ctx(override)` accepts a context stub implementing async `run`. This replaces
TypeScript's partial-object override with Python's structural TaskContext protocol.
`local_ctx` supports synchronous and asynchronous task bodies and keyword inputs.
It checks wiring and results; it does not prove durable dispatch, retries, or timeouts.

## Installation

```sh
pip install render-lab-test-utils
```
