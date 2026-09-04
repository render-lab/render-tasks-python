# Data health

Compose `kv.get`, `postgres.query`, and `snowflake.query` as three durable child
runs. The example reads a key and executes fixed `SELECT 1` queries; it performs
no data writes. A missing key is reported as keyPresent=false, while connection
failures propagate rather than appearing as healthy results.

Install from the repository with `uv sync --all-packages`, set the environment
variables in `.env.example`, then run:

```sh
render workflows dev -- uv run python -m examples.data_health.main
render workflows start data.health --local --input='[{"key":"health-probe","requestId":"12345678-1234-1234-1234-123456789abc"}]'
```

Supply a fresh UUID for each intended invocation and retain it across retries.
Snowflake may incur warehouse usage even for a read-only probe. This example has
hermetic composition tests; no real database/warehouse or hosted run is claimed.
