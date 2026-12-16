# render-lab-tasks-render-kv

<!-- verification:start -->
> **Experimental · Hosted verified · Python**
> 9/9 operations passed live checks, 9 on Render. Latest 2026-12-14. Results may predate this release.
> Pin an exact version. [See results](https://render-tasks-website.onrender.com/tasks/render-kv/#verification)

**Before running these operations**

- `kv.delete`, `kv.expire`, `kv.incr`, `kv.listPush`, `kv.set`, `kv.unlock` — Changes can remove data or affect running jobs. Use a test key prefix and check the key and lock owner before retrying.
<!-- verification:end -->

Nine Render Key Value tasks: `kv.get`, `kv.set`, `kv.incr`, `kv.expire`,
`kv.delete`, `kv.lock`, `kv.unlock`, `kv.listPush`, and `kv.listRange`.
Import `render_lab_tasks_render_kv.tasks` for explicit registration.
Each task also exports an injectable async `*_impl(ctx, input, *, deps=...)`.

`REDIS_URL` is read at first use. A linked Render Key Value instance provides
its private connection URL. There are no other credential requirements.

```python
from render_lab_tasks_render_kv.tasks import app, get_impl
# await get_impl(ctx, {"key": "example"})
```

Connections are closed after each raw invocation. Redis transport retries are
explicitly disabled. The durable policy allows three retries at 1s, 2s, 4s.
Increment and list append can execute twice if a connection fails after the
write. Lock acquisition uses SET NX EX; unlock uses one atomic compare-and-delete
Lua command. List append followed by TTL refresh is two Redis commands, matching
TypeScript; partial failure may leave a list without the requested TTL.

Hermetic tests verify command arguments and failure behavior. Test failover and
contention under your own workload before relying on locks.

## Installation

```sh
pip install render-lab-tasks-render-kv
```
