from render import Retry

WORKOS_AWAIT_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)
WORKOS_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
WORKOS_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
