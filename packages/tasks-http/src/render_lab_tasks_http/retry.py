from render import Retry

HTTP_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
POLL_RETRY = Retry(max_retries=360, wait_duration_ms=5_000, backoff_scaling=1)
NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
