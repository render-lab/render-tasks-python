from render import Retry

SNOWFLAKE_AWAIT_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
SNOWFLAKE_REQUEST_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
