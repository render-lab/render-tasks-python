from render import Retry

NO_RETRY = Retry(max_retries=0, wait_duration_ms=0, backoff_scaling=1)

E2B_RETRY = Retry(max_retries=3, wait_duration_ms=1000, backoff_scaling=2)
