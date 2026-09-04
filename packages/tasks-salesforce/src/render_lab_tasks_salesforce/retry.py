from render import Retry

SALESFORCE_AWAIT_RETRY = Retry(max_retries=240, wait_duration_ms=15000, backoff_scaling=1)
SALESFORCE_SAFE_WRITE_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
SALESFORCE_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1_000, backoff_scaling=1)
SALESFORCE_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1_000, backoff_scaling=2)
