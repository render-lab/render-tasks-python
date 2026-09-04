from render import Retry

BROWSERBASE_NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)
BROWSERBASE_CONVERGENT_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
BROWSERBASE_READ_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
