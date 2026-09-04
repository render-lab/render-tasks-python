from render import Retry

PG_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
