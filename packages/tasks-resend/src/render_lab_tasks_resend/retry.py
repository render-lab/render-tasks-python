from render import Retry

EMAIL_RETRY = Retry(max_retries=4, wait_duration_ms=1_000, backoff_scaling=2)
AWAIT_REPLY_RETRY = Retry(max_retries=240, wait_duration_ms=15000, backoff_scaling=1)
NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
