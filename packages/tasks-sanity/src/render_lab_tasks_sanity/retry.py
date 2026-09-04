from render import Retry

SANITY_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
