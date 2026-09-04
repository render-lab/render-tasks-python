from render import Retry

DATADOG_AWAIT_RETRY = Retry(max_retries=240, wait_duration_ms=15000, backoff_scaling=1)
DATADOG_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
DATADOG_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
