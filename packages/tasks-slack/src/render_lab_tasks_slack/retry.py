from render import Retry

SLACK_RETRY = Retry(max_retries=4, wait_duration_ms=1000, backoff_scaling=2)
AWAIT_RETRY = Retry(max_retries=360, wait_duration_ms=10000, backoff_scaling=1)

SLACK_NO_RETRY = Retry(max_retries=0, wait_duration_ms=1000, backoff_scaling=1)
